"""
Cloud-based training service.
Handles downloading training images from GCS, computing prototypes, and uploading checkpoints.
"""

import shutil
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
from PIL import Image
from torchvision import models

from core.features import (
    extract_features_from_tensor,
    normalize_features,
    compute_discriminative_direction,
    compute_optimal_threshold,
)
from core.transforms import get_training_transform
from data.serialization import extract_model_state, extract_checkpoint_metadata


# Constants
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
NUM_NEGATIVE_SAMPLES = 500
HARD_NEGATIVE_RATIO = 0.5


class TrainingService:
    """
    Service for cloud-based model training.
    Downloads images from GCS, computes prototypes, uploads checkpoints.
    """
    
    def __init__(
        self,
        db_module,
        gcs_module,
        model_service,
        cache_dir: Path,
    ):
        """
        Initialize training service.
        
        Args:
            db_module: Database module with training_images functions
            gcs_module: GCS module for downloading/uploading
            model_service: ModelService for loading base model
            cache_dir: Directory for temporary files
        """
        self.db = db_module
        self.gcs = gcs_module
        self.model_service = model_service
        self.cache_dir = cache_dir
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    def get_pending_species(self) -> List[Dict]:
        """Get species with pending training images."""
        return self.db.get_pending_training_images()
    
    def train_new_species(self, base_version: str = None) -> Dict:
        """
        Train prototypes for all pending species using images from GCS.
        Creates a NEW version (v2, v3, v4...) fine-tuned from the production model.
        
        Args:
            base_version: Base model version to build on. If None, uses the currently active model.
            
        Returns:
            Dict with training results including new version number
        """
        print(f"\n[TrainingService] Starting cloud-based training...")
        print(f"  Device: {self.device}")
        
        # Get the current production version to fine-tune from
        production = self.db.get_production_version()
        if production:
            parent_version_id = production['id']
            parent_version_number = production['version_number']
            base_version = production.get('version_type', 'original')
            print(f"  Fine-tuning from production: v{parent_version_number}")
        else:
            parent_version_id = None
            parent_version_number = 1
            base_version = "original"
            print(f"  No production version found, using original")
        
        # Create new version entry upfront
        new_version = self.db.create_new_version(
            parent_version_id=parent_version_id,
            status='candidate'
        )
        new_version_number = new_version['version_number']
        print(f"  Creating new version: v{new_version_number}")
        
        # 1. Get pending training images
        pending_species = self.get_pending_species()
        if not pending_species:
            # Clean up the version we created
            return {
                "status": "no_pending",
                "message": "No pending training images found",
                "trained_species": [],
                "version_number": None
            }
        
        print(f"\n[1] Found {len(pending_species)} species with pending images:")
        for sp in pending_species:
            print(f"    - {sp['species_name']}: {len(sp['gcs_paths'])} images")
        
        # 2. Load base checkpoint (from production or original)
        print(f"\n[2] Loading base model ({base_version})...")
        base_ckpt = None
        versions_to_try = [base_version]
        if base_version != "original":
            versions_to_try.append("original")
        
        for version in versions_to_try:
            try:
                self.model_service.clear_cache()
                base_ckpt = self.model_service.load_checkpoint(version_type=version)
                print(f"  Loaded {version} checkpoint successfully")
                base_version = version  # Update to actual version used
                break
            except Exception as e:
                print(f"  Could not load {version}: {e}")
                continue
        
        if base_ckpt is None:
            return {
                "status": "error",
                "message": f"Failed to load any base model checkpoint",
                "trained_species": []
            }
        
        # Extract metadata
        metadata = extract_checkpoint_metadata(base_ckpt)
        existing_prototypes = dict(metadata.get("prototypes", {}) or {})
        existing_thresholds = dict(metadata.get("prototype_thresholds", {}) or {})
        species_ids = list(metadata.get("species_ids") or self.db.get_species_ids())
        species_map = dict(self.db.get_species_mapping())
        num_old_classes = metadata.get("num_old_classes", 1081) or 1081
        print(f"  FC classes: {num_old_classes}")
        print(f"  Existing prototypes: {len(existing_prototypes)}")
        
        # 3. Create feature extractor
        print(f"\n[3] Creating feature extractor...")
        model = models.resnet50(weights=None)
        model.fc = torch.nn.Linear(2048, num_old_classes)
        state = extract_model_state(base_ckpt)
        model.load_state_dict(state, strict=False)
        model.to(self.device)
        model.eval()
        
        # 4. Load feature cache for negative sampling (always by version)
        print(f"\n[4] Loading feature cache for version: {base_version} ...")
        feature_cache = self._load_feature_cache(base_version)
        if feature_cache is None or feature_cache.size(0) == 0:
            return {
                "status": "error",
                "message": f"No feature cache found for negative sampling for version {base_version}",
                "trained_species": []
            }
        print(f"  Loaded {feature_cache.size(0)} cached features for negative sampling (version: {base_version})")
        
        # 5. Process each species
        print(f"\n[5] Training prototypes...")
        trained_species = []
        new_features_all = []
        new_species_ids_all = []
        all_image_ids = []
        
        for sp_data in pending_species:
            species_id = sp_data['species_id']
            species_name = sp_data['species_name']
            gcs_paths = sp_data['gcs_paths']
            image_ids = sp_data['image_ids']
            
            print(f"\n  Processing: {species_name} (ID: {species_id})")
            
            # Skip if already has prototype
            if species_id in existing_prototypes:
                print(f"    SKIPPING: Already has prototype")
                continue
            
            # Download images from GCS
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_path = Path(tmp_dir)
                print(f"    Downloading {len(gcs_paths)} images from GCS...")
                local_paths = self.gcs.download_training_images(gcs_paths, tmp_path, verbose=False)
                
                if len(local_paths) < 3:
                    print(f"    SKIPPING: Need at least 3 images, got {len(local_paths)}")
                    continue
                
                # Extract positive features
                print(f"    Extracting features from {len(local_paths)} images...")
                pos_features = self._extract_features_batch(model, local_paths)
                
                if pos_features is None or pos_features.size(0) == 0:
                    print(f"    SKIPPING: No valid features extracted")
                    continue
            
            # Select negative samples
            neg_features = self._select_negative_samples(pos_features, feature_cache)
            
            # Compute discriminative prototype
            prototype, threshold, metrics = self._compute_prototype(pos_features, neg_features)
            
            print(f"    Threshold: {threshold:.4f}")
            print(f"    Accuracy: {100*metrics['accuracy']:.1f}%")
            
            # Store results (prototypes only in checkpoint, not DB)
            existing_prototypes[species_id] = prototype
            existing_thresholds[species_id] = threshold
            if species_id not in species_ids:
                species_ids.append(species_id)
            species_map[species_id] = species_name
            self.db.add_training_record(
                species_id=species_id,
                folder_name=species_name.lower().replace(" ", "_"),
                num_images=len(local_paths),
                positive_recall=metrics["positive_recall"],
                negative_rejection=metrics["negative_rejection"],
                overall_accuracy=metrics["accuracy"],
                threshold=threshold,
                base_model=base_version
            )
            trained_species.append({
                "species_id": species_id,
                "species_name": species_name,
                "num_images": len(local_paths),
                "threshold": threshold,
                "accuracy": metrics["accuracy"]
            })
            new_features_all.append(pos_features)
            new_species_ids_all.extend([species_id] * pos_features.size(0))
            all_image_ids.extend(image_ids)
        
        if not trained_species:
            return {
                "status": "no_new",
                "message": "No new species trained (all may already have prototypes)",
                "trained_species": [],
                "version_number": new_version_number
            }
        
        # 6. Save checkpoint for new version
        print(f"\n[6] Saving checkpoint for v{new_version_number}...")
        new_ckpt = {
            "model": extract_model_state(base_ckpt),
            "species_ids": species_ids,
            "species_map": species_map,
            "prototypes": existing_prototypes,
            "prototype_thresholds": existing_thresholds,
            "num_old_classes": num_old_classes,
            "new_species": [(s["species_id"], s["species_name"]) for s in trained_species],
            "version_number": new_version_number,
            "parent_version_number": parent_version_number,
        }
        
        # Save with version number in filename
        local_checkpoint = self.cache_dir / f"resnet50_v{new_version_number}.tar"
        torch.save(new_ckpt, local_checkpoint)
        print(f"  Saved locally: {local_checkpoint.name}")
        
        # Upload to GCS with versioned path
        gcs_checkpoint_path = f"models/resnet50_v{new_version_number}.tar"
        self.gcs.upload_to_gcs(local_checkpoint, gcs_checkpoint_path)
        print(f"  Uploaded to GCS: {gcs_checkpoint_path}")
        
        # Update version with checkpoint path
        self.db.set_version_checkpoint(new_version_number, gcs_checkpoint_path)
        
        # Update feature cache with version number
        if new_features_all:
            combined_new = torch.cat(new_features_all, dim=0)
            self._update_feature_cache(combined_new, new_species_ids_all, f"v{new_version_number}")
        
        # Mark images as used
        self.db.mark_images_as_used(all_image_ids)
        print(f"  Marked {len(all_image_ids)} images as used")
        
        # Update version metadata
        with self.db.get_connection() as conn:
            conn.execute('''
                UPDATE model_versions 
                SET num_prototypes = ?, total_species = ?, updated_at = CURRENT_TIMESTAMP
                WHERE version_number = ?
            ''', (len(existing_prototypes), len(species_ids), new_version_number))
            conn.commit()
        
        print(f"\n[TrainingService] Training complete!")
        print(f"  New version: v{new_version_number}")
        print(f"  Trained {len(trained_species)} new species")
        print(f"  Total prototypes: {len(existing_prototypes)}")
        
        # [7] Auto-evaluate the new version
        print(f"\n[7] Auto-evaluating v{new_version_number}...")
        eval_result = self._evaluate_version(new_version_number)
        
        return {
            "status": "success",
            "message": f"Trained {len(trained_species)} new species as v{new_version_number}",
            "version_number": new_version_number,
            "trained_species": trained_species,
            "total_prototypes": len(existing_prototypes),
            "evaluation": eval_result
        }
    
    def _evaluate_version(self, version_number: int) -> Dict:
        """
        Evaluate a model version and save metrics.
        Called automatically after training completes.
        """
        try:
            from services.evaluation_service import evaluate_model_on_test_set
            
            print(f"  Running evaluation on test set for v{version_number}...")
            
            # Load and evaluate the specific version
            version_type = f"v{version_number}"
            metrics = evaluate_model_on_test_set(
                version_type=version_type,
                version_number=version_number
            )
            
            if metrics and metrics.get('metrics_combined'):
                combined = metrics['metrics_combined']
                accuracy = combined.get('accuracy', 0.0) or 0.0
                f1 = combined.get('f1_score', 0.0) or 0.0
                print(f"  Evaluation complete: accuracy={accuracy:.4f}, f1={f1:.4f}")
                return {"status": "success", "metrics": metrics}
            else:
                print("  Evaluation returned no metrics")
                return {"status": "warning", "message": "No metrics returned"}
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"  Warning: Evaluation failed: {e}")
            return {"status": "error", "message": str(e)}
    
    def accept_version(self, version_number: int) -> Dict:
        """
        Promote a specific version to production.
        
        Args:
            version_number: The version to promote (e.g., 2 for v2)
            
        Returns:
            Dict with accept results
        """
        print(f"\n[TrainingService] Accepting v{version_number} to production...")
        
        # Get the version to accept
        version = self.db.get_version_by_number(version_number)
        if not version:
            return {
                "status": "error",
                "message": f"Version v{version_number} not found"
            }
        
        checkpoint_path = version.get('checkpoint_path')
        if not checkpoint_path or not self.gcs.file_exists_in_gcs(checkpoint_path):
            return {
                "status": "error",
                "message": f"Checkpoint not found for v{version_number}"
            }
        
        # Get current production for comparison
        current_prod = self.db.get_production_version()
        if current_prod:
            print(f"  Current production: v{current_prod['version_number']}")
        
        # Activate the new version (this archives the old production)
        self.db.activate_version(version_number)
        
        # Mark any new species as accepted
        local_ckpt = self.cache_dir / f"resnet50_v{version_number}.tar"
        if not local_ckpt.exists():
            self.gcs.download_from_gcs(checkpoint_path, local_ckpt)
        
        ckpt = torch.load(local_ckpt, map_location="cpu", weights_only=False)
        metadata = extract_checkpoint_metadata(ckpt)
        new_species = metadata.get("new_species", [])
        
        for item in new_species:
            if len(item) >= 2:
                species_id = item[0]
                self.db.mark_species_accepted(species_id)
        
        print(f"  v{version_number} promoted to production!")
        
        return {
            "status": "success",
            "message": f"v{version_number} promoted to production",
            "version_number": version_number,
            "previous_production": current_prod['version_number'] if current_prod else None,
            "new_species": [{"species_id": s[0], "species_name": s[1]} for s in new_species]
        }
    
    def accept_experimental(self) -> Dict:
        """
        Legacy method - accepts the latest candidate version.
        """
        # Find the latest candidate
        versions = self.db.get_all_versions()
        candidates = [v for v in versions if v.get('status') == 'candidate']
        
        if not candidates:
            return {
                "status": "error",
                "message": "No candidate version found. Run training first."
            }
        
        latest_candidate = max(candidates, key=lambda v: v['version_number'])
        return self.accept_version(latest_candidate['version_number'])
    
    def _extract_features_batch(
        self, 
        model: torch.nn.Module, 
        image_paths: List[Path]
    ) -> Optional[torch.Tensor]:
        """Extract features from a batch of images."""
        transform = get_training_transform()
        features_list = []
        
        with torch.no_grad():
            for img_path in image_paths:
                try:
                    img = Image.open(img_path).convert("RGB")
                    x = transform(img).unsqueeze(0).to(self.device)
                    feat = extract_features_from_tensor(model, x)
                    features_list.append(feat.cpu())
                except Exception:
                    pass  # Skip bad images
        
        if not features_list:
            return None
        
        return torch.cat(features_list, dim=0)
    
    def _select_negative_samples(
        self,
        pos_features: torch.Tensor,
        neg_pool: torch.Tensor,
    ) -> torch.Tensor:
        """Select hard and easy negative samples."""
        pos_norm = normalize_features(pos_features)
        neg_norm = normalize_features(neg_pool)
        
        pos_mean = pos_norm.mean(dim=0)
        
        # Find hardest negatives (most similar to positive mean)
        similarities = (neg_norm @ pos_mean).numpy()
        sorted_indices = np.argsort(-similarities)
        
        # Mix of hard and easy negatives
        num_hard = int(NUM_NEGATIVE_SAMPLES * HARD_NEGATIVE_RATIO)
        num_easy = NUM_NEGATIVE_SAMPLES - num_hard
        
        hard_indices = sorted_indices[:num_hard]
        easy_indices = sorted_indices[num_hard:]
        np.random.shuffle(easy_indices)
        easy_indices = easy_indices[:num_easy]
        
        selected = np.concatenate([hard_indices, easy_indices])
        return neg_pool[selected]
    
    def _compute_prototype(
        self,
        pos_features: torch.Tensor,
        neg_features: torch.Tensor,
    ) -> Tuple[torch.Tensor, float, Dict]:
        """Compute discriminative prototype and threshold."""
        prototype, stats = compute_discriminative_direction(pos_features, neg_features)
        
        # Compute similarities for threshold
        pos_norm = normalize_features(pos_features)
        neg_norm = normalize_features(neg_features)
        pos_sims = (pos_norm @ prototype)
        neg_sims = (neg_norm @ prototype)
        
        threshold, metrics = compute_optimal_threshold(pos_sims, neg_sims)
        
        return prototype, threshold, metrics
    
    def _load_feature_cache(self, version: str) -> Optional[torch.Tensor]:
        """Load feature cache for negative sampling."""
        from training.feature_cache import load_feature_cache
        
        cache = load_feature_cache(version, verbose=False)
        return cache.get("features")
    
    def _update_feature_cache(
        self, 
        new_features: torch.Tensor, 
        species_ids: List[str],
        cache_type: str
    ):
        """Update feature cache with new features."""
        from training.feature_cache import load_feature_cache, save_feature_cache
        
        cache = load_feature_cache(cache_type, verbose=False)
        existing = cache.get("features")
        existing_ids = cache.get("species_ids", [])
        
        if existing is not None:
            combined = torch.cat([existing, new_features], dim=0)
            combined_ids = existing_ids + species_ids
        else:
            combined = new_features
            combined_ids = species_ids
        
        save_feature_cache(combined, combined_ids, cache_type, verbose=False)
        print(f"  Updated {cache_type} feature cache: {combined.size(0)} total features")
    
    def _copy_feature_cache(self, from_type: str, to_type: str):
        """Copy feature cache from one type to another."""
        from training.feature_cache import copy_cache
        copy_cache(from_type, to_type)
