# Plant species classifier - loads model and runs predictions
# This module provides backward-compatible interface using new pure functions

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import models

# Import new pure functions
from core.transforms import get_inference_transform
from core.features import extract_features_from_tensor, normalize_features
from core.prediction import run_prediction_pipeline

ML_DIR = Path(__file__).resolve().parent
from db import get_species_mapping, get_species_ids, get_prototypes, get_active_checkpoint_path, get_model_checkpoint_path
from utils.gcs import download_from_gcs, file_exists_in_gcs, CACHE_DIR

LOCAL_CACHE_DIR = CACHE_DIR

# SQLite database path
DB_PATH = ML_DIR / "ml_data.db"

# caches
_species_map_cache = None
_checkpoint_cache = None
_prototypes_cache = None


def clear_cache():
    """Clear all in-memory caches to force reload from database."""
    global _species_map_cache, _checkpoint_cache, _prototypes_cache
    _species_map_cache = None
    _checkpoint_cache = None
    _prototypes_cache = None
    print("[model_loader] Cache cleared")


def _get_checkpoint_path():
    """
    Resolve a valid checkpoint path, preferring the active model.
    Falls back to 'accepted' then 'original' if active is missing.
    """
    candidates = []
    active = get_active_checkpoint_path()
    if active:
        candidates.append(active)
    # Fallbacks by version type
    for vt in ["accepted", "original"]:
        cp = get_model_checkpoint_path(vt)
        if cp:
            candidates.append(cp)
    
    last_error = None
    for gcs_blob_path in candidates:
        # Try multiple local paths
        potential_paths = [
            ML_DIR / gcs_blob_path,  # Direct path from ML_DIR (e.g., ml/models/resnet50_original.tar)
            LOCAL_CACHE_DIR / Path(gcs_blob_path).name,  # Cache directory with filename only
        ]
        
        # Check if any local path exists
        for local_path in potential_paths:
            if local_path.exists():
                print(f"[model_loader] Using local checkpoint: {local_path}")
                return local_path
        
        # Try GCS download to cache directory
        try:
            local_path = LOCAL_CACHE_DIR / Path(gcs_blob_path).name
            if file_exists_in_gcs(gcs_blob_path):
                print(f"[model_loader] Downloading checkpoint from GCS: {gcs_blob_path}")
                downloaded_path = download_from_gcs(gcs_blob_path, local_path)
                print(f"[model_loader] Downloaded to: {downloaded_path}")
                return downloaded_path
        except Exception as e:
            last_error = e
            print(f"[model_loader] GCS check/download failed for {gcs_blob_path}: {e}")
    
    raise FileNotFoundError(f"No valid checkpoint found. Last error: {last_error}")


def _load_checkpoint() -> dict:
    global _checkpoint_cache
    if _checkpoint_cache is None:
        checkpoint_path = _get_checkpoint_path()
        try:
            print(f"[model_loader] Loading checkpoint from: {checkpoint_path}")
            _checkpoint_cache = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
            print(f"[model_loader] Checkpoint loaded successfully")
        except Exception as e:
            print(f"[model_loader] ERROR loading checkpoint: {e}")
            # Try to remove corrupted file and retry once
            if checkpoint_path.exists():
                print(f"[model_loader] Removing potentially corrupted file: {checkpoint_path}")
                checkpoint_path.unlink()
            raise RuntimeError(f"Failed to load checkpoint from {checkpoint_path}: {e}")
    return _checkpoint_cache


def load_model():
    ckpt = _load_checkpoint()
    num_old = ckpt.get("num_old_classes", 1081)
    
    model = models.resnet50(weights=None)
    model.fc = torch.nn.Linear(2048, num_old)
    
    state = ckpt.get("model") or ckpt.get("model_state_dict") or ckpt
    model.load_state_dict(state, strict=False)
    model.eval()
    return model


def load_species_mapping():
    """Load species ID to name mapping from SQLite database."""
    global _species_map_cache
    if _species_map_cache is not None:
        return _species_map_cache
    
    _species_map_cache = get_species_mapping()
    print(f"[model_loader] Loaded {len(_species_map_cache)} species from SQLite")
    return _species_map_cache


def load_index_to_species_id():
    """Load ordered list of species IDs (for FC layer index mapping)."""
    # Try checkpoint first (has correct order for FC layer)
    ckpt = _load_checkpoint()
    species_ids = ckpt.get("species_ids")
    if species_ids is not None:
        return species_ids
    
    # Fallback: get from SQLite (sorted)
    return get_species_ids(original_only=True)


def load_prototypes():
    """Load prototype vectors and thresholds for new species."""
    global _prototypes_cache
    if _prototypes_cache is not None:
        return _prototypes_cache
    
    prototypes, thresholds = get_prototypes()
    
    # If no prototypes in DB, check checkpoint (for backwards compatibility)
    if not prototypes:
        ckpt = _load_checkpoint()
        prototypes = ckpt.get("prototypes", {})
        thresholds = ckpt.get("prototype_thresholds", {})
    
    _prototypes_cache = (prototypes, thresholds)
    if prototypes:
        print(f"[model_loader] Loaded {len(prototypes)} prototypes")
    return _prototypes_cache


def extract_features(model, x):
    """Extract features before FC layer.
    
    Delegates to pure function from core.features.
    """
    return extract_features_from_tensor(model, x)


def clear_cache():
    global _checkpoint_cache, _species_map_cache, _prototypes_cache
    _checkpoint_cache = None
    _species_map_cache = None
    _prototypes_cache = None


def predict_species(
    image_path=None,
    model=None,
    species_map=None,
    index_to_id=None,
    top_k=5,
    prototypes=None,
    thresholds=None,
    pil_image=None
):
    """
    Predict species for an image.
    
    Uses new pure prediction pipeline internally.
    """
    if prototypes is None or thresholds is None:
        prototypes, thresholds = load_prototypes()
    
    # Get transform
    transform = get_inference_transform()
    
    # Accept either a file path or a PIL image directly
    if pil_image is not None:
        image = pil_image.convert('RGB')
    elif image_path is not None:
        image = Image.open(image_path).convert('RGB')
    else:
        raise ValueError("Either image_path or pil_image must be provided")
    
    image_tensor = transform(image).unsqueeze(0)
    
    with torch.no_grad():
        logits = model(image_tensor)
        features = extract_features_from_tensor(model, image_tensor)
        features_norm = normalize_features(features)
    
    # Use pure prediction pipeline
    results = run_prediction_pipeline(
        logits=logits,
        features=features_norm,
        index_to_species_id=index_to_id,
        species_map=species_map,
        prototypes=prototypes,
        thresholds=thresholds,
        top_k=top_k,
    )
    
    # Convert to old dict format for backward compatibility
    return [r.to_dict() for r in results]


if __name__ == "__main__":
    print(f"Database: {DB_PATH}")
    print(f"Database exists: {DB_PATH.exists()}")
    print(f"Local cache dir: {LOCAL_CACHE_DIR}")
    print()
    
    # Show checkpoint paths from database
    for version_type in ["original", "accepted", "experimental"]:
        gcs_path = get_model_checkpoint_path(version_type)
        print(f"  {version_type}: {gcs_path or 'not set'}")
    print()
    
    model = load_model()
    species_map = load_species_mapping()
    prototypes, thresholds = load_prototypes()
    
    print(f"FC classes: {model.fc.out_features}")
    print(f"Species in map: {len(species_map)}")
    print(f"Prototypes: {len(prototypes)}")
    for sid in prototypes:
        print(f"  - {species_map.get(sid, sid)} (threshold: {thresholds.get(sid, 'N/A')})")
