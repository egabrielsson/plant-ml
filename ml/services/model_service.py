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
    
    def clear_cache(self) -> None:
        """Clear all caches."""
        self._checkpoint_cache = None
        self._species_map_cache = None
        self._prototypes_cache = None
        self._model_cache = None
    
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
            # Check active checkpoint first (like model_loader does)
            active = self.db.get_active_checkpoint_path()
            if active:
                candidates.append(active)
            
            # Fallbacks by version type
            versions_to_try = []
            if use_experimental:
                versions_to_try.append("experimental")
            versions_to_try.extend(["accepted", "original"])
            
            for vt in versions_to_try:
                cp = self.db.get_model_checkpoint_path(vt)
                if cp:
                    candidates.append(cp)
        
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
        """
        Load the ResNet50 model with trained weights.
        """
        # Clear model cache if version_type is specified
        if version_type is not None:
            self._model_cache = None
        
        if self._model_cache is not None:
            return self._model_cache
        
        ckpt = self.load_checkpoint(version_type=version_type)
        num_old = ckpt.get("num_old_classes", 1081)
        
        model = models.resnet50(weights=None)
        model.fc = torch.nn.Linear(2048, num_old)
        
        # Try multiple state dict keys (like model_loader does)
        state = ckpt.get("model") or ckpt.get("model_state_dict") or ckpt
        model.load_state_dict(state, strict=False)
        model.eval()
        
        self._model_cache = model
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
        """Load prototype vectors and thresholds."""
        if self._prototypes_cache is not None:
            return self._prototypes_cache
        
        prototypes, thresholds = self.db.get_prototypes()
        
        # Fallback: check checkpoint
        if not prototypes:
            ckpt = self.load_checkpoint()
            prototypes = ckpt.get("prototypes", {})
            thresholds = ckpt.get("prototype_thresholds", {})
        
        self._prototypes_cache = (prototypes, thresholds)
        return self._prototypes_cache

