# Train new species using discriminative prototypes

import argparse
import sys
from pathlib import Path

import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image
from torchvision import models

ML_DIR = Path(__file__).resolve().parent.parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

# Import from new structure
from core.features import (
    extract_features_from_tensor,
    normalize_features,
    compute_discriminative_direction,
    compute_optimal_threshold,
)
from core.transforms import get_training_transform
from training.feature_cache import (
    load_feature_cache,
    copy_cache,
    add_to_feature_cache,
    get_cache_stats,
)
from data.serialization import extract_model_state, extract_checkpoint_metadata
from db import (
    add_species,
    add_prototype,
    add_training_record,
    get_species_mapping,
    get_species_ids,
    update_model_version,
    get_species_count,
    get_prototype_count,
    get_model_checkpoint_path,
    set_model_checkpoint_path,
)
from utils.gcs import download_checkpoint, upload_checkpoint, CACHE_DIR

# Paths - scripts run from ml/ directory
NEW_SPECIES_ROOT = ML_DIR / "training" / "new_species"
DB_PATH = ML_DIR / "ml_data.db"
LOCAL_CACHE_DIR = CACHE_DIR

# Constants
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
NUM_NEGATIVE_SAMPLES = 500
HARD_NEGATIVE_RATIO = 0.5


def find_new_species():
    """Find folders with training images in training/new_species/"""
    if not NEW_SPECIES_ROOT.exists():
        NEW_SPECIES_ROOT.mkdir(parents=True, exist_ok=True)
        return []
    
    species = []
    for folder in sorted(NEW_SPECIES_ROOT.iterdir()):
        if not folder.is_dir() or folder.name.lower() == "placeholder":
            continue
        images = [p for p in folder.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS]
        if images:
            species.append((folder.name, images))
    return species


def extract_features_batch(model, images, device, desc="Extracting"):
    """Extract features from a batch of images."""
    transform = get_training_transform()
    
    features_list = []
    model.eval()
    
    with torch.no_grad():
        for i, img_path in enumerate(images):
            if (i + 1) % 50 == 0:
                print(f"    {desc}: {i+1}/{len(images)}", flush=True)
            try:
                img = Image.open(img_path).convert("RGB")
                x = transform(img).unsqueeze(0).to(device)
                feat = extract_features_from_tensor(model, x)
                features_list.append(feat.cpu())
            except Exception:
                pass  # Skip bad images
    
    if not features_list:
        raise ValueError("No valid images found")
    
    return torch.cat(features_list, dim=0)  # (N, 2048)


def compute_discriminative_prototype(positive_features, negative_features):
    """LDA-like: find direction that separates positive from negative.
    
    Uses pure functions from core.features.
    """
    # Compute discriminative direction
    prototype, stats = compute_discriminative_direction(positive_features, negative_features)
    
    # Compute similarities for threshold calculation
    pos_norm = normalize_features(positive_features)
    neg_norm = normalize_features(negative_features)
    
    pos_sims = (pos_norm @ prototype).numpy()
    neg_sims = (neg_norm @ prototype).numpy()
    
    print(f"\n    Positive similarities: min={stats['pos_min']:.4f}, max={stats['pos_max']:.4f}, mean={stats['pos_mean']:.4f}")
    print(f"    Negative similarities: min={stats['neg_min']:.4f}, max={stats['neg_max']:.4f}, mean={stats['neg_mean']:.4f}")
    
    # Compute optimal threshold and metrics
    threshold, metrics = compute_optimal_threshold(
        torch.tensor(pos_sims),
        torch.tensor(neg_sims)
    )
    
    print(f"    Threshold: {threshold:.4f}")
    print(f"    Training accuracy: {100*metrics['accuracy']:.1f}%")
    print(f"      Positive recall: {100*metrics['positive_recall']:.1f}%")
    print(f"      Negative rejection: {100*metrics['negative_rejection']:.1f}%")
    
    return prototype, threshold, {
        "positive_recall": metrics["positive_recall"],
        "negative_rejection": metrics["negative_rejection"],
        "overall_accuracy": metrics["accuracy"],
    }


def save_to_sqlite(species_id, species_name, prototype, threshold, folder_name, num_images, metrics, base_model):
    """Save species data to SQLite database."""
    # Add species to species table
    added = add_species(species_id, species_name, is_original=False)
    if added:
        print(f"    [DB] Added species: {species_id}")
    else:
        print(f"    [DB] Species {species_id} already exists")
    
    # Add prototype
    add_prototype(species_id, prototype, threshold)
    print(f"    [DB] Added prototype for {species_id}")
    
    # Record training history
    add_training_record(
        species_id=species_id,
        folder_name=folder_name,
        num_images=num_images,
        positive_recall=metrics["positive_recall"],
        negative_rejection=metrics["negative_rejection"],
        overall_accuracy=metrics["overall_accuracy"],
        threshold=threshold,
        base_model=base_model
    )
    print(f"    [DB] Recorded training history")


def main():
    parser = argparse.ArgumentParser(description="Add new species with discriminative prototypes")
    parser.add_argument("--experimental", action="store_true", help="Build on experimental model")
    parser.add_argument("--accepted", action="store_true", help="Build on accepted model (default)")
    parser.add_argument("--original", action="store_true", help="Build on original model (fresh start)")
    args = parser.parse_args()
    
    # select base checkpoint type
    if args.original:
        base_cache = "original"
    elif args.experimental:
        base_cache = "experimental"
    else:
        base_cache = "accepted"
    
    print("=" * 60)
    print("ADD NEW SPECIES (Discriminative Prototype)")
    print("=" * 60)
    print(f"Database: {DB_PATH}")
    print(f"Base model: {base_cache}")
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    # 1. Find new species
    print("\n[1] Scanning training/new_species/...")
    new_species = find_new_species()
    if not new_species:
        print("  No species found!")
        print(f"  Add images to: {NEW_SPECIES_ROOT}/your_species_name/")
        return 1
    for name, images in new_species:
        print(f"  {name}: {len(images)} images")
    
    # 2. Load base checkpoint
    print("\n[2] Loading model...")
    try:
        base_checkpoint = download_checkpoint(base_cache, get_model_checkpoint_path)
    except FileNotFoundError as e:
        print(f"  Error: {e}")
        return 1
    
    print(f"  Loading: {base_checkpoint.name}")
    ckpt = torch.load(base_checkpoint, map_location="cpu", weights_only=False)
    
    # Extract metadata using pure function
    metadata = extract_checkpoint_metadata(ckpt)
    
    # Get species info from SQLite
    old_species_map = get_species_mapping()
    old_species_ids = get_species_ids()
    print(f"  [DB] Loaded {len(old_species_ids)} species IDs")
    
    # Get existing prototypes from checkpoint
    existing_prototypes = metadata.get("prototypes", {})
    existing_thresholds = metadata.get("prototype_thresholds", {})
    
    num_old = metadata.get("num_old_classes", 1081)
    print(f"  FC classes: {num_old}")
    print(f"  Existing prototypes: {len(existing_prototypes)}")
    
    # 3. Create model for feature extraction
    print("\n[3] Creating feature extractor...")
    model = models.resnet50(weights=None)
    model.fc = torch.nn.Linear(2048, num_old)
    
    state = extract_model_state(ckpt)
    model.load_state_dict(state, strict=False)
    model.to(device)
    model.eval()
    
    # 4. Load negative features from cache
    print("\n[4] Loading negative features...")
    copy_cache(base_cache, "experimental")
    
    cache = load_feature_cache("experimental")
    cached_features = cache.get("features")
    
    if cached_features is None or cached_features.size(0) == 0:
        print("    ERROR: No feature cache found!")
        print("    Download features_original.pt.")
        return 1
    
    print(f"    Using cached features: {cached_features.size(0)} samples")
    all_neg_features = cached_features
    
    # 5. Compute discriminative prototypes
    print("\n[5] Computing discriminative prototypes...")
    prototypes = dict(existing_prototypes)
    thresholds = dict(existing_thresholds)
    new_species_list = []
    
    for folder_name, images in new_species:
        print(f"\n  Processing: {folder_name}")
        
        # Check if this species already has a prototype (skip if already trained)
        # Use same matching logic as below
        species_name_normalized = folder_name.replace("_", " ").title()
        folder_lower = folder_name.lower()
        species_lower = species_name_normalized.lower()
        existing_species_id = None
        
        for sid, sname in old_species_map.items():
            sname_lower = sname.lower()
            if (sname_lower == species_lower or
                sname_lower == folder_lower or
                sname_lower.replace(" ", "_") == folder_lower or
                sname_lower.replace("_", " ") == species_lower or
                sname == folder_name):
                if sid in prototypes:
                    print(f"    SKIPPING: {folder_name} already has prototype (species_id={sid}, name={sname})")
                    existing_species_id = sid
                    break
        
        if existing_species_id and existing_species_id in prototypes:
            continue
        
        # Extract positive features
        print(f"    Extracting positive features ({len(images)} images)...")
        pos_features = extract_features_batch(model, images, device, "Positive")
        pos_norm = normalize_features(pos_features)
        pos_mean = pos_norm.mean(dim=0)
        
        # Use cached negative features
        all_neg_norm = normalize_features(all_neg_features)
        
        # find hardest negatives (most similar to positive)
        neg_similarities = (all_neg_norm @ pos_mean).numpy()
        sorted_indices = np.argsort(-neg_similarities)
        
        # mix of hard and easy negatives
        num_hard = int(NUM_NEGATIVE_SAMPLES * HARD_NEGATIVE_RATIO)
        num_easy = NUM_NEGATIVE_SAMPLES - num_hard
        
        hard_indices = sorted_indices[:num_hard]
        easy_indices = sorted_indices[num_hard:]
        np.random.shuffle(easy_indices)
        easy_indices = easy_indices[:num_easy]
        
        selected_indices = np.concatenate([hard_indices, easy_indices])
        neg_features = all_neg_features[selected_indices]
        
        print(f"    Selected {len(selected_indices)} negatives: {num_hard} hard + {num_easy} easy")
        
        # Compute discriminative prototype using pure functions
        prototype, threshold, metrics = compute_discriminative_prototype(pos_features, neg_features)
        
        # Check if species already exists in database (from upload)
        # Try multiple matching strategies since naming may be inconsistent
        species_name = folder_name.replace("_", " ").title()
        existing_db_species = None
        for sid, sname in old_species_map.items():
            # Match normalized name, original folder name, or variations
            sname_lower = sname.lower()
            folder_lower = folder_name.lower()
            species_lower = species_name.lower()
            
            if (sname_lower == species_lower or  # "Alocasia Mac Test" == "Alocasia Mac Test"
                sname_lower == folder_lower or   # "alocasia_mac_test" == "alocasia_mac_test"
                sname_lower.replace(" ", "_") == folder_lower or  # "alocasia mac test" -> "alocasia_mac_test"
                sname_lower.replace("_", " ") == species_lower or  # "alocasia_mac_test" -> "alocasia mac test"
                sname == folder_name):           # Exact match
                existing_db_species = sid
                print(f"    Found matching species in DB: {sid} ({sname})")
                break
        
        if existing_db_species:
            species_id = existing_db_species
            print(f"    Using existing species_id from DB: {species_id}")
        else:
            # new species get IDs after the last existing one
            max_id = max(int(sid) for sid in old_species_ids)
            species_id = str(max_id + 1 + len(prototypes) - len(existing_prototypes))
            print(f"    Created new species_id: {species_id}")
        
        # Store in checkpoint data structures
        prototypes[species_id] = prototype
        thresholds[species_id] = threshold
        old_species_map[species_id] = species_name
        if species_id not in old_species_ids:
            old_species_ids.append(species_id)
        
        save_to_sqlite(
            species_id=species_id,
            species_name=species_name,
            prototype=prototype,
            threshold=threshold,
            folder_name=folder_name,
            num_images=len(images),
            metrics=metrics,
            base_model=base_cache
        )
        
        # add to cache so future training can use as negatives
        add_to_feature_cache(pos_features, species_id, "experimental")
        
        new_species_list.append((species_id, species_name, folder_name))
        print(f"    -> Added as species ID {species_id}: {species_name}")
    
    # 6. Save experimental checkpoint
    print("\n[6] Saving experimental checkpoint...")
    new_ckpt = {
        "model": extract_model_state(ckpt),
        "species_ids": old_species_ids,
        "species_map": old_species_map,
        "prototypes": prototypes,
        "prototype_thresholds": thresholds,
        "num_old_classes": num_old,
        "new_species": new_species_list,
    }
    
    # Save to local cache first
    local_checkpoint_path = LOCAL_CACHE_DIR / "resnet50_experimental.tar"
    torch.save(new_ckpt, local_checkpoint_path)
    print(f"  Saved locally: {local_checkpoint_path.name}")
    
    # Upload to GCS
    upload_checkpoint(local_checkpoint_path, "experimental", set_model_checkpoint_path)
    
    # Update model_versions in SQLite
    species_count = get_species_count()
    proto_count = get_prototype_count()
    update_model_version(
        "experimental",
        num_prototypes=proto_count,
        total_species=species_count["total"]
    )
    print(f"  [DB] Updated model_versions")
    
    # Show stats
    stats = get_cache_stats("experimental")
    
    print("\n" + "=" * 60)
    print("DONE!")
    print("=" * 60)
    print(f"Total prototypes: {len(prototypes)}")
    print(f"Experimental cache: {stats['total_features']} features, {stats['num_species']} species")
    return 0


if __name__ == "__main__":
    exit(main())

