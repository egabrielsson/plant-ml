# Train new species using discriminative prototypes
# Uses database for species, prototypes, and training history

import argparse
import sys
from pathlib import Path

import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image
from torchvision import models, transforms

# Add ml/ to path for imports
ML_DIR = Path(__file__).parent.parent.parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

# Add retrain_model to path for feature_cache import
RETRAIN_MODEL_DIR = Path(__file__).parent
if str(RETRAIN_MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(RETRAIN_MODEL_DIR))

from feature_cache import load_feature_cache, copy_cache, add_to_feature_cache, get_cache_stats
from ml.db import (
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
from ml.utils.gcs import download_checkpoint, upload_checkpoint, CACHE_DIR

# Paths
NEW_SPECIES_ROOT = RETRAIN_MODEL_DIR / "new_species"
DB_PATH = ML_DIR / "ml_data.db"
LOCAL_CACHE_DIR = CACHE_DIR

# Constants
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
NUM_NEGATIVE_SAMPLES = 500
HARD_NEGATIVE_RATIO = 0.5


def find_new_species():
    """Find folders with training images in new_species/"""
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


def extract_features(model, x):
    """Forward pass up to avgpool, skip FC layer."""
    x = model.conv1(x)
    x = model.bn1(x)
    x = model.relu(x)
    x = model.maxpool(x)
    x = model.layer1(x)
    x = model.layer2(x)
    x = model.layer3(x)
    x = model.layer4(x)
    x = model.avgpool(x)
    x = torch.flatten(x, 1)
    return x


def extract_features_batch(model, images, device, desc="Extracting"):
    """Extract features from a batch of images."""
    transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    
    features_list = []
    model.eval()
    
    with torch.no_grad():
        for i, img_path in enumerate(images):
            if (i + 1) % 50 == 0:
                print(f"    {desc}: {i+1}/{len(images)}", flush=True)
            try:
                img = Image.open(img_path).convert("RGB")
                x = transform(img).unsqueeze(0).to(device)
                feat = extract_features(model, x)
                features_list.append(feat.cpu())
            except Exception:
                pass  # Skip bad images
    
    if not features_list:
        raise ValueError("No valid images found")
    
    return torch.cat(features_list, dim=0)  # (N, 2048)


def compute_discriminative_prototype(positive_features, negative_features):
    """LDA-like: find direction that separates positive from negative."""
    pos_norm = F.normalize(positive_features, dim=1)
    neg_norm = F.normalize(negative_features, dim=1)
    
    pos_mean = pos_norm.mean(dim=0)
    neg_mean = neg_norm.mean(dim=0)
    
    diff = pos_mean - neg_mean
    prototype = F.normalize(diff.unsqueeze(0), dim=1).squeeze(0)
    
    # Compute similarities
    pos_sims = (pos_norm @ prototype).numpy()
    neg_sims = (neg_norm @ prototype).numpy()
    
    print(f"\n    Positive similarities: min={pos_sims.min():.4f}, max={pos_sims.max():.4f}, mean={pos_sims.mean():.4f}")
    print(f"    Negative similarities: min={neg_sims.min():.4f}, max={neg_sims.max():.4f}, mean={neg_sims.mean():.4f}")
    
    # threshold = midpoint between class means
    pos_proj_mean = pos_sims.mean()
    neg_proj_mean = neg_sims.mean()
    threshold = (pos_proj_mean + neg_proj_mean) / 2
    
    pos_correct = (pos_sims > threshold).sum()
    neg_correct = (neg_sims <= threshold).sum()
    accuracy = (pos_correct + neg_correct) / (len(pos_sims) + len(neg_sims))
    
    pos_recall = pos_correct / len(pos_sims)
    neg_rejection = neg_correct / len(neg_sims)
    
    print(f"    Threshold: {threshold:.4f}")
    print(f"    Training accuracy: {100*accuracy:.1f}%")
    print(f"      Positive recall: {100*pos_recall:.1f}%")
    print(f"      Negative rejection: {100*neg_rejection:.1f}%")
    
    return prototype, threshold, {
        "positive_recall": float(pos_recall),
        "negative_rejection": float(neg_rejection),
        "overall_accuracy": float(accuracy),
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
    print("\n[1] Scanning new_species/...")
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
    
    # Get species info from SQLite
    old_species_map = get_species_mapping()
    old_species_ids = get_species_ids()
    print(f"  [DB] Loaded {len(old_species_ids)} species IDs")
    
    # Get existing prototypes from checkpoint
    existing_prototypes = ckpt.get("prototypes", {})
    existing_thresholds = ckpt.get("prototype_thresholds", {})
    
    num_old = ckpt.get("num_old_classes", 1081)
    print(f"  FC classes: {num_old}")
    print(f"  Existing prototypes: {len(existing_prototypes)}")
    
    # 3. Create model for feature extraction
    print("\n[3] Creating feature extractor...")
    model = models.resnet50(weights=None)
    model.fc = torch.nn.Linear(2048, num_old)
    
    state = ckpt.get("model") or ckpt.get("model_state_dict")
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
        
        # Extract positive features
        print(f"    Extracting positive features ({len(images)} images)...")
        pos_features = extract_features_batch(model, images, device, "Positive")
        pos_norm = F.normalize(pos_features, dim=1)
        pos_mean = pos_norm.mean(dim=0)
        
        # Use cached negative features
        all_neg_norm = F.normalize(all_neg_features, dim=1)
        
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
        
        # Compute discriminative prototype
        prototype, threshold, metrics = compute_discriminative_prototype(pos_features, neg_features)
        
        # new species get IDs after the last existing one
        max_id = max(int(sid) for sid in old_species_ids)
        species_id = str(max_id + 1 + len(prototypes) - len(existing_prototypes))
        species_name = folder_name.replace("_", " ").title()
        
        # Store in checkpoint data structures
        prototypes[species_id] = prototype
        thresholds[species_id] = threshold
        old_species_map[species_id] = species_name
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
        "model": ckpt.get("model") or ckpt.get("model_state_dict"),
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
