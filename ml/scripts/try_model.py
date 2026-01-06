# Test model predictions on sample images
# Usage: python -m ml.scripts.test_model [--original|--accepted|--experimental]

import argparse
import sys
from pathlib import Path
from collections import defaultdict

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from model_loader import predict_species, clear_cache, load_species_mapping, load_index_to_species_id
from db import get_model_checkpoint_path
from utils.gcs import download_checkpoint

# Samples directory relative to project root
SAMPLES_DIR = Path(__file__).parent.parent.parent / "data" / "samples"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def get_species_name(full_name):
    # just first 2 words, e.g. 'Alocasia macrorrhizos'
    parts = full_name.strip().split()
    if len(parts) >= 2:
        return f"{parts[0]} {parts[1]}"
    return full_name


def merge_duplicate_predictions(predictions, top_k=5):
    # same species can appear multiple times, merge them
    merged = defaultdict(lambda: {"confidence": 0.0, "original_name": ""})
    
    for pred in predictions:
        species_name = get_species_name(pred["species_name"])
        merged[species_name]["confidence"] += pred["confidence"]
        if not merged[species_name]["original_name"]:
            merged[species_name]["original_name"] = pred["species_name"]
    
    result = [{"species_name": data["original_name"], "confidence": data["confidence"]} 
              for data in merged.values()]
    result.sort(key=lambda x: x["confidence"], reverse=True)
    
    for i, pred in enumerate(result[:top_k], 1):
        pred["rank"] = i
    
    return result[:top_k]


def test_single_image(image_path, model, species_map, index_to_id, prototypes, thresholds):
    predictions = predict_species(str(image_path), model, species_map, index_to_id, top_k=20, prototypes=prototypes, thresholds=thresholds)
    merged = merge_duplicate_predictions(predictions, top_k=3)
    
    top = merged[0] if merged else None
    return top


def test_all_samples(model, species_map, index_to_id, prototypes, thresholds):
    if not SAMPLES_DIR.exists():
        print(f"Samples directory not found: {SAMPLES_DIR}")
        return
    
    images = [f for f in SAMPLES_DIR.iterdir() 
              if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS]
    
    if not images:
        print(f"No images found in {SAMPLES_DIR}")
        return
    
    print(f"Testing {len(images)} images from {SAMPLES_DIR}\n", flush=True)
    print("=" * 70, flush=True)
    
    for img_path in sorted(images):
        top = test_single_image(img_path, model, species_map, index_to_id, prototypes, thresholds)
        if top:
            print(f"{img_path.name}", flush=True)
            print(f"  → {top['species_name']}: {top['confidence']:.1%}", flush=True)
        else:
            print(f"{img_path.name}", flush=True)
            print(f"  → No prediction", flush=True)
        print(flush=True)
    
    print("=" * 70, flush=True)


def load_specific_model(checkpoint_path):
    import torch
    from torchvision import models
    
    ckpt = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    num_old = ckpt.get("num_old_classes", 1081)
    
    model = models.resnet50(weights=None)
    model.fc = torch.nn.Linear(2048, num_old)
    model.load_state_dict(ckpt.get("model", ckpt), strict=False)
    model.eval()
    
    return model, ckpt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test model predictions on sample images")
    parser.add_argument("--accepted", action="store_true", help="Test accepted model")
    parser.add_argument("--original", action="store_true", help="Test original model")
    parser.add_argument("--experimental", action="store_true", help="Test experimental model (default)")
    args = parser.parse_args()
    
    # Select checkpoint version
    if args.original:
        version_type = "original"
        print("Testing ORIGINAL model")
    elif args.accepted:
        version_type = "accepted"
        print("Testing ACCEPTED model")
    else:
        version_type = "experimental"
        print("Testing EXPERIMENTAL model")
    
    # Download checkpoint from GCS
    try:
        checkpoint = download_checkpoint(version_type, get_model_checkpoint_path)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        exit(1)
    
    clear_cache()  # Clear cache to get fresh checkpoint
    model, ckpt = load_specific_model(checkpoint)
    
    # Load species info from checkpoint
    species_map = ckpt.get("species_map", {})
    if not species_map:
        species_map = load_species_mapping()
    
    index_to_id = ckpt.get("species_ids", [])
    if not index_to_id:
        index_to_id = load_index_to_species_id()
    
    # Show prototype info
    prototypes = ckpt.get("prototypes", {})
    thresholds = ckpt.get("prototype_thresholds", {})
    print(f"Prototype species: {len(prototypes)}")
    for sid in prototypes:
        thresh = thresholds.get(sid, "N/A")
        print(f"  - {species_map.get(sid, sid)} (threshold: {thresh})")
    print()

    # Run on all samples
    test_all_samples(model, species_map, index_to_id, prototypes, thresholds)

