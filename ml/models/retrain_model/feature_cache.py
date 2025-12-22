# Feature cache - stores pre-extracted features for fast training

import shutil
from pathlib import Path

import torch

CACHE_DIR = Path(__file__).parent
ORIGINAL_CACHE = CACHE_DIR / "features_original.pt"
ACCEPTED_CACHE = CACHE_DIR / "features_accepted.pt"
EXPERIMENTAL_CACHE = CACHE_DIR / "features_experimental.pt"
LEGACY_CACHE = CACHE_DIR / "replay_features.pt"


def _get_cache_path(cache_type):
    if cache_type == "original":
        return ORIGINAL_CACHE
    elif cache_type == "accepted":
        return ACCEPTED_CACHE
    elif cache_type == "experimental":
        return EXPERIMENTAL_CACHE
    else:
        raise ValueError(f"Unknown cache type: {cache_type}")


def load_feature_cache(cache_type="accepted"):
    """
    Load feature cache (features tensor + species IDs).
    
    Returns:
        dict with keys: "features" (Tensor or None), "species_ids" (list)
    """
    cache_path = _get_cache_path(cache_type)
    
    if cache_path.exists():
        cache = torch.load(cache_path, map_location="cpu", weights_only=False)
        features = cache.get("features")
        if features is not None:
            print(f"  Loaded {features.size(0)} features from {cache_path.name}")
        return cache
    
    # Fallback: try legacy cache for migration
    if LEGACY_CACHE.exists():
        print(f"  Migrating legacy cache to {cache_path.name}...")
        cache = torch.load(LEGACY_CACHE, map_location="cpu", weights_only=False)
        torch.save(cache, cache_path)
        return cache
    
    return {"features": None, "species_ids": []}


def save_feature_cache(features, species_ids, cache_type="experimental"):
    """Save feature cache to .pt file."""
    cache_path = _get_cache_path(cache_type)
    torch.save({
        "features": features,
        "species_ids": species_ids,
    }, cache_path)
    print(f"  Saved {len(species_ids)} features to {cache_path.name}")


def copy_cache(from_type, to_type):
    """Copy cache from one type to another."""
    src = _get_cache_path(from_type)
    dst = _get_cache_path(to_type)
    
    if src.exists():
        shutil.copy2(src, dst)
        print(f"  Copied {src.name} → {dst.name}")
    else:
        print(f"  Warning: {src.name} not found, starting with empty cache")


def add_to_feature_cache(new_features, new_species_id, cache_type="experimental"):
    """
    Append new species features to cache.
    
    Returns:
        Number of features added
    """
    cache = load_feature_cache(cache_type)
    
    existing_features = cache.get("features")
    existing_ids = cache.get("species_ids", [])
    
    new_ids = [new_species_id] * new_features.size(0)
    
    if existing_features is not None:
        combined_features = torch.cat([existing_features, new_features], dim=0)
        combined_ids = existing_ids + new_ids
    else:
        combined_features = new_features
        combined_ids = new_ids
    
    # Save to .pt file
    cache_path = _get_cache_path(cache_type)
    torch.save({
        "features": combined_features,
        "species_ids": combined_ids,
    }, cache_path)
    print(f"  Added {len(new_ids)} features to {cache_path.name}")
    
    return len(new_ids)


def get_cache_stats(cache_type="accepted"):
    """Get statistics about a feature cache."""
    cache = load_feature_cache(cache_type)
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


if __name__ == "__main__":
    print("Feature Cache Status")
    print("=" * 50)
    
    for ct in ["original", "accepted", "experimental"]:
        print(f"\n{ct.upper()}:")
        path = _get_cache_path(ct)
        if path.exists():
            stats = get_cache_stats(ct)
            print(f"  File: {path.name}")
            print(f"  Features: {stats['total_features']}")
            print(f"  Species: {stats['num_species']}")
        else:
            print(f"  Not found")
