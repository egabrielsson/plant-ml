# promote experimental model to production
# copies checkpoint and cache, cleans up training images
import shutil
import argparse
from pathlib import Path

import torch

from feature_cache import get_cache_stats, copy_cache

MODELS_DIR = Path(__file__).parent.parent
RETRAIN_DIR = Path(__file__).parent
EXPERIMENTAL_CHECKPOINT = MODELS_DIR / "resnet50_experimental.tar"
ACCEPTED_CHECKPOINT = MODELS_DIR / "resnet50_accepted.tar"
NEW_SPECIES_DIR = RETRAIN_DIR / "new_species"


def clear_new_species_folder(folder_name):
    folder = NEW_SPECIES_DIR / folder_name
    if folder.exists() and folder.is_dir():
        shutil.rmtree(folder)
        return True
    return False


def main():
    parser = argparse.ArgumentParser(description="Accept trained model")
    parser.add_argument("--yes", "-y", action="store_true", help="Skip confirmation")
    args = parser.parse_args()
    
    print("=" * 50)
    print("Accept Experimental Model")
    print("=" * 50)
    
    # Check experimental exists
    if not EXPERIMENTAL_CHECKPOINT.exists():
        print(f"\nError: No experimental model found!")
        print(f"Run add_species.py first to train a model.")
        return 1
    
    # Load and show info
    print("\n[1] Loading experimental checkpoint...")
    ckpt = torch.load(EXPERIMENTAL_CHECKPOINT, map_location="cpu", weights_only=False)
    
    num_classes = len(ckpt.get("species_ids", []))
    new_species = ckpt.get("new_species", [])
    prototypes = ckpt.get("prototypes", {})
    
    print(f"  Total classes: {num_classes}")
    print(f"  Prototype-based species: {len(prototypes)}")
    
    if new_species:
        print(f"\n  New species in this model:")
        for item in new_species:
            # Handle both old format (sid, name) and new format (sid, name, folder)
            if len(item) == 3:
                sid, name, folder = item
            else:
                sid, name = item
                folder = name
            print(f"    - {name} (ID: {sid}, folder: {folder})")
    
    # Confirm
    if not args.yes:
        print(f"\nThis will make the experimental model your new production model.")
        response = input("Proceed? [y/N]: ").strip().lower()
        if response != 'y':
            print("Aborted.")
            return 0
    
    # Copy checkpoint
    print("\n[2] Promoting experimental → accepted...")
    shutil.copy2(EXPERIMENTAL_CHECKPOINT, ACCEPTED_CHECKPOINT)
    print(f"  Checkpoint copied!")
    
    # copy cache (has new species features from training)
    print("\n[3] Promoting experimental cache → accepted cache...")
    copy_cache("experimental", "accepted")
    
    # remove training images (already in cache now)
    if new_species:
        print("\n[4] Cleaning up new_species folder...")
        for item in new_species:
            if len(item) == 3:
                sid, name, folder = item
            else:
                sid, name = item
                folder = name.lower().replace(" ", "_")
            
            if clear_new_species_folder(folder):
                print(f"  - Removed new_species/{folder}/")
    
    # Show cache stats
    stats = get_cache_stats("accepted")
    
    # Summary
    print("\n" + "=" * 50)
    print("SUCCESS!")
    print("=" * 50)
    print(f"  Accepted model: {ACCEPTED_CHECKPOINT.name}")
    print(f"  Total classes: {num_classes}")
    print(f"  Feature cache: {stats['total_features']} features from {stats['num_species']} species")
    print(f"\n  Next: Add more species to new_species/ and run add_species.py")
