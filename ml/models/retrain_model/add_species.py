# train new species using discriminative prototypes
import json
from pathlib import Path

import torch
import torch.nn.functional as F
from torchvision import models, transforms
from PIL import Image
import numpy as np

from feature_cache import load_feature_cache, copy_cache, add_to_feature_cache, get_cache_stats

NEW_SPECIES_ROOT = Path(__file__).parent / "new_species"
ML_ROOT = Path(__file__).parent.parent
ORIGINAL_CHECKPOINT = ML_ROOT / "resnet50_original.tar"
ACCEPTED_CHECKPOINT = ML_ROOT / "resnet50_accepted.tar"
EXPERIMENTAL_CHECKPOINT = ML_ROOT / "resnet50_experimental.tar"
SPECIES_MAP_JSON = ML_ROOT / "plantnet300K_species_id_2_name_full.json"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
NUM_NEGATIVE_SAMPLES = 500
HARD_NEGATIVE_RATIO = 0.5


def load_json(path):
    for enc in ("utf-8", "utf-8-sig", "utf-16", "utf-16-le"):
        try:
            with open(path, encoding=enc) as f:
                return json.load(f)
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError(f"Cannot decode {path}")


def find_new_species():
    species = []
    for folder in sorted(NEW_SPECIES_ROOT.iterdir()):
        if not folder.is_dir() or folder.name.lower() == "placeholder":
            continue
        images = [p for p in folder.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS]
        if images:
            species.append((folder.name, images))
    return species


def extract_features(model, x):
    # forward pass up to avgpool, skip FC layer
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
    # standard ImageNet preprocessing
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
            except Exception as e:
                pass  # Skip bad images
    
    if not features_list:
        raise ValueError("No valid images found")
    
    return torch.cat(features_list, dim=0)  # (N, 2048)


def compute_discriminative_prototype(positive_features, negative_features):
    # LDA-like: find direction that separates positive from negative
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
    
    print(f"    Threshold: {threshold:.4f}")
    print(f"    Training accuracy: {100*accuracy:.1f}%")
    print(f"      Positive recall: {100*pos_correct/len(pos_sims):.1f}%")
    print(f"      Negative rejection: {100*neg_correct/len(neg_sims):.1f}%")
    
    return prototype, threshold


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Add new species with discriminative prototypes")
    parser.add_argument("--experimental", action="store_true", help="Build on experimental model")
    parser.add_argument("--accepted", action="store_true", help="Build on accepted model (default)")
    parser.add_argument("--original", action="store_true", help="Build on original model (fresh start)")
    args = parser.parse_args()
    
    # select base checkpoint
    if args.original:
        base_checkpoint = ORIGINAL_CHECKPOINT
        base_cache = "original"
    elif args.experimental:
        base_checkpoint = EXPERIMENTAL_CHECKPOINT
        base_cache = "experimental"
    else:
        base_checkpoint = ACCEPTED_CHECKPOINT
        base_cache = "accepted"
    
    print("=" * 60)
    print("ADD NEW SPECIES (Discriminative Prototype)")
    print("=" * 60)
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    # 1. Find new species
    print("\n[1] Scanning new_species/...")
    new_species = find_new_species()
    if not new_species:
        print("  No species found!")
        return 1
    for name, images in new_species:
        print(f"  {name}: {len(images)} images")
    
    # 2. Load base checkpoint
    print("\n[2] Loading model...")
    if not base_checkpoint.exists():
        print(f"  Error: {base_checkpoint.name} not found!")
        return 1
    
    print(f"  Loading: {base_checkpoint.name}")
    ckpt = torch.load(base_checkpoint, map_location="cpu", weights_only=False)
    
    # Get species info
    old_species_ids = ckpt.get("species_ids", [])
    old_species_map = ckpt.get("species_map", {})
    existing_prototypes = ckpt.get("prototypes", {})
    existing_thresholds = ckpt.get("prototype_thresholds", {})
    
    if not old_species_ids:
        old_species_map = load_json(SPECIES_MAP_JSON)
        old_species_ids = list(old_species_map.keys())
    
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
    
    # 4. Load or extract negative features from cache
    print("\n[4] Loading negative features...")
    
    # copy base cache to experimental
    copy_cache(base_cache, "experimental")
    
    cache = load_feature_cache("experimental")
    cached_features = cache.get("features")
    
    if cached_features is None or cached_features.size(0) == 0:
        print("    ERROR: No feature cache found!")
        print("    Download features_original.pt from GCS first.")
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
        # these are the species most likely to cause false positives
        neg_similarities = (all_neg_norm @ pos_mean).numpy()
        sorted_indices = np.argsort(-neg_similarities)  # Descending
        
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
        print(f"    Hard negative similarity range: {neg_similarities[hard_indices].min():.4f} - {neg_similarities[hard_indices].max():.4f}")
        print(f"    Easy negative similarity range: {neg_similarities[easy_indices].min():.4f} - {neg_similarities[easy_indices].max():.4f}")
        
        # Compute discriminative prototype using selected negatives
        prototype, threshold = compute_discriminative_prototype(pos_features, neg_features)
        
        # new species get IDs after the last existing one
        max_id = max(int(sid) for sid in old_species_ids)
        species_id = str(max_id + 1 + len(prototypes))
        
        species_name = folder_name.replace("_", " ").title()
        
        prototypes[species_id] = prototype
        thresholds[species_id] = threshold
        old_species_map[species_id] = species_name
        old_species_ids.append(species_id)
        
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
    
    torch.save(new_ckpt, EXPERIMENTAL_CHECKPOINT)
    print(f"  Saved: {EXPERIMENTAL_CHECKPOINT.name}")
    
    # Show cache stats
    stats = get_cache_stats("experimental")
    
    print("\n" + "=" * 60)
    print("DONE!")
    print("=" * 60)
    print(f"Total prototypes: {len(prototypes)}")
    print(f"Experimental cache: {stats['total_features']} features, {stats['num_species']} species")
    return 0


if __name__ == "__main__":
    exit(main())
