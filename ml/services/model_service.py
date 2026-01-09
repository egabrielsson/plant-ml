"""
Model loading service.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
from torchvision import models


class ModelService:
    """
    Service for loading and managing ML models.
    """
    
    def __init__(
        self,
        db_module,
        gcs_module,
        cache_dir: Path,
        ml_dir: Path,
    ):
        """
        Initialize model service.
        """
        self.db = db_module
        self.gcs = gcs_module
        self.cache_dir = cache_dir
        self.ml_dir = ml_dir
        
        # Caches
        self._checkpoint_cache: Optional[dict] = None
        self._species_map_cache: Optional[Dict[str, str]] = None
        self._prototypes_cache: Optional[Tuple[dict, dict]] = None
        self._model_cache: Optional[torch.nn.Module] = None
        self._current_version: Optional[str] = None  # Track currently loaded version
    
    def clear_cache(self, clear_files: bool = False) -> None:
        """Clear all in-memory caches. Optionally clear local cached files too."""
        self._checkpoint_cache = None
        self._species_map_cache = None
        self._prototypes_cache = None
        self._model_cache = None
        
        if clear_files:
            # Remove cached checkpoint files to force re-download from GCS
            for ckpt_file in self.cache_dir.glob("*.tar"):
                try:
                    ckpt_file.unlink()
                    print(f"[ModelService] Cleared cached file: {ckpt_file.name}")
                except Exception as e:
                    print(f"[ModelService] Warning: Could not delete {ckpt_file}: {e}")
    
    def get_checkpoint_path(self, use_experimental: bool = True, version_type: Optional[str] = None) -> Path:
        """
        Get local path to checkpoint, downloading if needed.
        """
        candidates = []
        
        # If specific version requested, use only that
        if version_type:
            gcs_blob_path = self.db.get_model_checkpoint_path(version_type)
            if gcs_blob_path:
                candidates.append(gcs_blob_path)
        else:
            # Check active checkpoint first
            active = self.db.get_active_checkpoint_path()
            if active:
                candidates.append(active)
            
            # Always include the default original model as fallback
            candidates.append("models/resnet50_original.tar")
        
        last_error = None
        for gcs_blob_path in candidates:
            # Try multiple local paths (like model_loader does)
            # 1. Direct path from ML_DIR (e.g., ml/models/resnet50_original.tar)
            potential_paths = [
                self.ml_dir / gcs_blob_path,  # Direct path
                self.cache_dir / Path(gcs_blob_path).name,  # Cache directory with filename only
            ]
            
            # Check if any local path exists
            for local_path in potential_paths:
                if local_path.exists():
                    return local_path
            
            # Try GCS download to cache directory
            try:
                local_path = self.cache_dir / Path(gcs_blob_path).name
                if self.gcs.file_exists_in_gcs(gcs_blob_path):
                    downloaded_path = self.gcs.download_from_gcs(gcs_blob_path, local_path)
                    return downloaded_path
            except Exception as e:
                last_error = e
        
        raise FileNotFoundError(f"No valid checkpoint found. Last error: {last_error}")
    
    def load_checkpoint(self, version_type: Optional[str] = None) -> dict:
        """Load checkpoint, using cache if available. Includes error recovery."""
        # Clear cache if version_type is specified (to force reload of specific version)
        if version_type is not None:
            self._checkpoint_cache = None
        
        if self._checkpoint_cache is None:
            checkpoint_path = self.get_checkpoint_path(version_type=version_type)
            try:
                self._checkpoint_cache = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
            except Exception as e:
                # Try to remove corrupted file and retry once (like model_loader does)
                if checkpoint_path.exists():
                    checkpoint_path.unlink()
                raise RuntimeError(f"Failed to load checkpoint from {checkpoint_path}: {e}")
        return self._checkpoint_cache
    
    def load_model(self, version_type: Optional[str] = None) -> torch.nn.Module:
        """Load the ResNet50 model with trained weights."""
        if version_type is not None:
            if self._current_version != version_type:
                print(f"[ModelService] Version changed from {self._current_version} to {version_type}")
                self._model_cache = None
                self._checkpoint_cache = None
        
        if self._model_cache is not None:
            print(f"[ModelService] Using cached model (version: {self._current_version})")
            return self._model_cache
        
        ckpt = self.load_checkpoint(version_type=version_type)
        num_old = ckpt.get("num_old_classes", 1081)
        
        print(f"[ModelService] Loading model with {num_old} classes...")
        model = models.resnet50(weights=None)
        model.fc = torch.nn.Linear(2048, num_old)
        
        # Try multiple state dict keys (like model_loader does)
        state = ckpt.get("model") or ckpt.get("model_state_dict") or ckpt
        model.load_state_dict(state, strict=False)
        model.eval()
        
        self._model_cache = model
        if version_type:
            self._current_version = version_type
        
        print(f"[ModelService] Model loaded successfully (version: {self._current_version})")
        return model
    
    def load_model_by_version(self, version_number: int) -> torch.nn.Module:
        """
        Load model by numeric version number.
        
        Args:
            version_number: The version number (1, 2, 3, etc.)
            
        Returns:
            Loaded model ready for inference
        """
        version_info = self.db.get_version_by_number(version_number)
        if not version_info:
            raise ValueError(f"Version {version_number} not found")
        
        checkpoint_path = version_info.get("checkpoint_path")
        if not checkpoint_path:
            raise ValueError(f"Version {version_number} has no checkpoint")
        
        version_key = f"v{version_number}"
        
        # Check if already loaded
        if self._current_version == version_key and self._model_cache is not None:
            print(f"[ModelService] Using cached model (version: {version_key})")
            return self._model_cache
        
        # Clear caches for new version
        self._model_cache = None
        self._checkpoint_cache = None
        
        # Load checkpoint from GCS
        local_path = self.cache_dir / Path(checkpoint_path).name
        if not local_path.exists():
            if self.gcs.file_exists_in_gcs(checkpoint_path):
                self.gcs.download_from_gcs(checkpoint_path, local_path)
            else:
                raise FileNotFoundError(f"Checkpoint not found in GCS: {checkpoint_path}")
        
        # Load checkpoint
        ckpt = torch.load(local_path, map_location="cpu", weights_only=False)
        self._checkpoint_cache = ckpt
        
        num_old = ckpt.get("num_old_classes", 1081)
        print(f"[ModelService] Loading model v{version_number} with {num_old} classes...")
        
        model = models.resnet50(weights=None)
        model.fc = torch.nn.Linear(2048, num_old)
        
        state = ckpt.get("model") or ckpt.get("model_state_dict") or ckpt
        model.load_state_dict(state, strict=False)
        model.eval()
        
        self._model_cache = model
        self._current_version = version_key
        
        print(f"[ModelService] Model v{version_number} loaded successfully")
        return model
    
    def load_species_mapping(self) -> Dict[str, str]:
        """Load species ID to name mapping from database."""
        if self._species_map_cache is not None:
            return self._species_map_cache
        
        self._species_map_cache = self.db.get_species_mapping()
        return self._species_map_cache
    
    def load_index_to_species_id(self) -> List[str]:
        """Load ordered list of species IDs for FC layer mapping."""
        ckpt = self.load_checkpoint()
        species_ids = ckpt.get("species_ids")
        if species_ids is not None:
            return species_ids
        
        # Fallback: get from database
        return self.db.get_species_ids(original_only=True)
    
    def load_prototypes(self) -> Tuple[Dict[str, torch.Tensor], Dict[str, float]]:
        """Load prototype vectors and thresholds from the active checkpoint."""
        if self._prototypes_cache is not None:
            return self._prototypes_cache
        
        # Load prototypes from checkpoint (not database)
        # This ensures original model has no prototypes, experimental has trained ones
        ckpt = self.load_checkpoint()
        prototypes = ckpt.get("prototypes", {})
        thresholds = ckpt.get("prototype_thresholds", {})
        
        self._prototypes_cache = (prototypes, thresholds)
        return self._prototypes_cache

