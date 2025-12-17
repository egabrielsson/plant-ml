# Promote experimental model to production

import shutil
import argparse
import sys
from pathlib import Path

import torch

from feature_cache import get_cache_stats, copy_cache
from ml.db import (
    mark_species_accepted,
    update_model_version,
    get_species_count,
    get_prototype_count,
    get_database_stats,
)

# Add ml/ to path for imports
ML_DIR = Path(__file__).parent.parent.parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

# Add retrain_model to path for feature_cache import
RETRAIN_MODEL_DIR = Path(__file__).parent
if str(RETRAIN_MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(RETRAIN_MODEL_DIR))

MODELS_DIR = Path(__file__).parent.parent
EXPERIMENTAL_CHECKPOINT = MODELS_DIR / "resnet50_experimental.tar"
ACCEPTED_CHECKPOINT = MODELS_DIR / "resnet50_accepted.tar"
NEW_SPECIES_DIR = RETRAIN_MODEL_DIR / "new_species"

# SQLite database path
DB_PATH = ML_DIR / "ml_data.db"


def clear_new_species_folder(folder_name):
    """Remove processed training images."""
    folder = NEW_SPECIES_DIR / folder_name
    if folder.exists() and folder.is_dir():
        shutil.rmtree(folder)
        return True
    return False


def mark_accepted_in_sqlite(new_species):
    """Mark species as accepted in SQLite database."""
    # Mark each new species as accepted
    for item in new_species:
        if len(item) == 3:
            sid, name, _ = item
        else:
            sid, name = item
        
        if mark_species_accepted(sid):
            print(f"    [DB] Marked {sid} ({name}) as accepted")
    
    # Update model_versions for 'accepted'
    species_count = get_species_count()
    proto_count = get_prototype_count()
    update_model_version(
        "accepted",
        num_prototypes=proto_count,
        total_species=species_count["total"]
    )
    print(f"    [DB] Updated 'accepted' model version")


def main():
    parser = argparse.ArgumentParser(description="Accept trained model")
    parser.add_argument("--yes", "-y", action="store_true", help="Skip confirmation")
    args = parser.parse_args()
    
    print("=" * 50)
    print("Accept Experimental Model")
    print("=" * 50)
    print(f"Database: {DB_PATH}")
    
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
    
    # Copy cache
    print("\n[3] Promoting experimental cache → accepted cache...")
    copy_cache("experimental", "accepted")
    
    # Mark species as accepted
    if new_species:
        print("\n[4] Updating in DB database...")
        mark_accepted_in_sqlite(new_species)
    
    # Remove training images
    if new_species:
        print("\n[5] Cleaning up new_species folder...")
        for item in new_species:
            if len(item) == 3:
                sid, name, folder = item
            else:
                sid, name = item
                folder = name.lower().replace(" ", "_")
            
            if clear_new_species_folder(folder):
                print(f"  - Removed new_species/{folder}/")
    
    # Show stats
    stats = get_cache_stats("accepted")
    
    # Summary
    print("\n" + "=" * 50)
    print("SUCCESS!")
    print("=" * 50)
    print(f"  Accepted model: {ACCEPTED_CHECKPOINT.name}")
    print(f"  Total classes: {num_classes}")
    print(f"  Feature cache: {stats['total_features']} features from {stats['num_species']} species")
    
    # Show SQLite status
    db_stats = get_database_stats()
    print(f"\n  SQLite Database:")
    print(f"    Species: {db_stats['species']['total']} ({db_stats['species']['added']} user-added)")
    print(f"    Prototypes: {db_stats['prototypes']}")
    
    print(f"\n  Next: Add more species to new_species/ and run add_species.py")
    return 0


if __name__ == "__main__":
    exit(main())
