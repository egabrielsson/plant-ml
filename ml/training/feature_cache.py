"""
Feature cache management.
"""

import shutil
import sys
from pathlib import Path
from typing import Dict, List, Optional

import torch

# Add ml directory to path if not already there
ml_dir = Path(__file__).resolve().parent.parent
if str(ml_dir) not in sys.path:
    sys.path.insert(0, str(ml_dir))
from data.serialization import validate_feature_cache_structure


# Default cache directory (can be overridden)
DEFAULT_CACHE_DIR = Path(__file__).parent


def get_cache_path(cache_type: str, cache_dir: Optional[Path] = None) -> Path:
    """
    Get path to cache file for a given type.
    
    Args:
        cache_type: One of 'original', 'accepted', 'experimental'
        cache_dir: Optional custom cache directory
        
    Returns:
        Path to cache file
        
    Raises:
        ValueError if invalid cache_type
    """
    cache_dir = cache_dir or DEFAULT_CACHE_DIR
    
    cache_files = {
        "original": "features_original.pt",
        "accepted": "features_accepted.pt",
        "experimental": "features_experimental.pt",
    }
    
    if cache_type not in cache_files:
        raise ValueError(f"Unknown cache type: {cache_type}. Must be one of {list(cache_files.keys())}")
    
    return cache_dir / cache_files[cache_type]


def load_feature_cache(
    cache_type: str = "accepted",
    cache_dir: Optional[Path] = None,
    verbose: bool = True,
) -> Dict:
    """
    Load feature cache from file.
    
    Args:
        cache_type: One of 'original', 'accepted', 'experimental'
        cache_dir: Optional custom cache directory
        verbose: Whether to print loading messages
        
    Returns:
        Dict with 'features' (Tensor or None) and 'species_ids' (list)
    """
    cache_path = get_cache_path(cache_type, cache_dir)
    
    if cache_path.exists():
        cache = torch.load(cache_path, map_location="cpu", weights_only=False)
        
        # Validate structure
        errors = validate_feature_cache_structure(cache)
        if errors:
            raise ValueError(f"Invalid cache structure: {errors}")
        
        features = cache.get("features")
        if features is not None and verbose:
            print(f"  Loaded {features.size(0)} features from {cache_path.name}")
        return cache
    
    return {"features": None, "species_ids": []}


def save_feature_cache(
    features: torch.Tensor,
    species_ids: List[str],
    cache_type: str = "experimental",
    cache_dir: Optional[Path] = None,
    verbose: bool = True,
) -> Path:
    """
    Save feature cache to file.
    
    Args:
        features: Feature tensor (N, 2048)
        species_ids: List of species IDs (length N)
        cache_type: One of 'original', 'accepted', 'experimental'
        cache_dir: Optional custom cache directory
        verbose: Whether to print saving messages
        
    Returns:
        Path to saved cache file
    """
    cache_path = get_cache_path(cache_type, cache_dir)
    
    cache_data = {
        "features": features,
        "species_ids": species_ids,
    }
    
    # Validate before saving
    errors = validate_feature_cache_structure(cache_data)
    if errors:
        raise ValueError(f"Invalid cache data: {errors}")
    
    torch.save(cache_data, cache_path)
    
    if verbose:
        print(f"  Saved {len(species_ids)} features to {cache_path.name}")
    
    return cache_path


def copy_cache(
    from_type: str,
    to_type: str,
    cache_dir: Optional[Path] = None,
    verbose: bool = True,
) -> bool:
    """
    Copy cache from one type to another.
    
    Args:
        from_type: Source cache type
        to_type: Destination cache type
        cache_dir: Optional custom cache directory
        verbose: Whether to print messages
        
    Returns:
        True if copy succeeded, False if source not found
    """
    src = get_cache_path(from_type, cache_dir)
    dst = get_cache_path(to_type, cache_dir)
    
    if src.exists():
        shutil.copy2(src, dst)
        if verbose:
            print(f"  Copied {src.name} → {dst.name}")
        return True
    else:
        if verbose:
            print(f"  Warning: {src.name} not found, starting with empty cache")
        return False


def add_to_feature_cache(
    new_features: torch.Tensor,
    new_species_id: str,
    cache_type: str = "experimental",
    cache_dir: Optional[Path] = None,
    verbose: bool = True,
) -> int:
    """
    Append new species features to cache.
    
    Args:
        new_features: Feature tensor for new species (N, 2048)
        new_species_id: Species ID for all new features
        cache_type: Cache type to update
        cache_dir: Optional custom cache directory
        verbose: Whether to print messages
        
    Returns:
        Number of features added
    """
    cache = load_feature_cache(cache_type, cache_dir, verbose=False)
    
    existing_features = cache.get("features")
    existing_ids = cache.get("species_ids", [])
    
    new_ids = [new_species_id] * new_features.size(0)
    
    if existing_features is not None:
        combined_features = torch.cat([existing_features, new_features], dim=0)
        combined_ids = existing_ids + new_ids
    else:
        combined_features = new_features
        combined_ids = new_ids
    
    save_feature_cache(
        combined_features, 
        combined_ids, 
        cache_type, 
        cache_dir,
        verbose=False,
    )
    
    if verbose:
        print(f"  Added {len(new_ids)} features to {cache_type} cache")
    
    return len(new_ids)


def get_cache_stats(
    cache_type: str = "accepted",
    cache_dir: Optional[Path] = None,
) -> Dict:
    """
    Get statistics about a feature cache.
    
    Args:
        cache_type: Cache type to analyze
        cache_dir: Optional custom cache directory
        
    Returns:
        Dict with total_features, num_species, and species counts
    """
    cache = load_feature_cache(cache_type, cache_dir, verbose=False)
    features = cache.get("features")
    species_ids = cache.get("species_ids", [])
    
    if features is None:
        return {"total_features": 0, "num_species": 0, "species": {}}
    
    species_counts = {}
    for sid in species_ids:
        species_counts[sid] = species_counts.get(sid, 0) + 1
    
    return {
        "total_features": features.size(0),
        "num_species": len(species_counts),
        "species": species_counts,
    }

