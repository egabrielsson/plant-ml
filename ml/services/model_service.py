"""
Model loading service.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
from torchvision import models

from ..data.serialization import extract_model_state, extract_checkpoint_metadata


class ModelService:
    """
    Service for loading and managing ML models.
    """
    
    def __init__(
        self,
        db_module,
        gcs_module,
        cache_dir: Path,
    ):
        """
        Initialize model service.
        """
        self.db = db_module
        self.gcs = gcs_module
        self.cache_dir = cache_dir
        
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
    
    def get_checkpoint_path(self, use_experimental: bool = True) -> Path:
        """
        Get local path to checkpoint, downloading if needed.
        
        Args:
            use_experimental: Whether to prefer experimental version
            
        Returns:
            Path to local checkpoint file
            
        Raises:
            FileNotFoundError if no checkpoint available
        """
        versions_to_try = []
        if use_experimental:
            versions_to_try.append("experimental")
        versions_to_try.extend(["accepted", "original"])
        
        for version_type in versions_to_try:
            gcs_blob_path = self.db.get_model_checkpoint_path(version_type)
            if not gcs_blob_path:
                continue
            
            # Check local cache
            local_path = self.cache_dir / Path(gcs_blob_path).name
            if local_path.exists():
                return local_path
            
            # Check GCS
            if self.gcs.file_exists_in_gcs(gcs_blob_path):
                downloaded_path = self.gcs.download_from_gcs(gcs_blob_path, local_path)
                return downloaded_path
        
        raise FileNotFoundError("No model checkpoint found in GCS or locally")
    
    def load_checkpoint(self) -> dict:
        """Load checkpoint, using cache if available."""
        if self._checkpoint_cache is None:
            path = self.get_checkpoint_path()
            self._checkpoint_cache = torch.load(path, map_location="cpu", weights_only=False)
        return self._checkpoint_cache
    
    def load_model(self) -> torch.nn.Module:
        """
        Load the ResNet50 model with trained weights.
        
        Returns:
            Model ready for inference (eval mode)
        """
        if self._model_cache is not None:
            return self._model_cache
        
        ckpt = self.load_checkpoint()
        metadata = extract_checkpoint_metadata(ckpt)
        num_classes = metadata["num_old_classes"]
        
        model = models.resnet50(weights=None)
        model.fc = torch.nn.Linear(2048, num_classes)
        
        state = extract_model_state(ckpt)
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

