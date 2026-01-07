import shutil
import argparse
import sys
from pathlib import Path

import torch

ML_DIR = Path(__file__).resolve().parent.parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

# Import from new structure
from training.feature_cache import get_cache_stats, copy_cache
from data.serialization import extract_checkpoint_metadata
from db import (
    mark_species_accepted,
    update_model_version,
    get_species_count,
    get_prototype_count,
    get_database_stats,
    get_model_checkpoint_path,
    set_model_checkpoint_path,
)
from utils.gcs import download_checkpoint, upload_checkpoint, file_exists_in_gcs, CACHE_DIR

# Paths - scripts run from ml/ directory
NEW_SPECIES_DIR = ML_DIR / "training" / "new_species"
LOCAL_CACHE_DIR = CACHE_DIR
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
    
    # Check experimental exists in GCS
    experimental_gcs_path = get_model_checkpoint_path("experimental")
    if not experimental_gcs_path or not file_exists_in_gcs(experimental_gcs_path):
        print(f"\nError: No experimental model found in GCS!")
        print(f"Run scripts/add_species.py first to train a model.")
        return 1
    
    # Load and show info
    print("\nLoading experimental checkpoint from GCS...")
    try:
        experimental_checkpoint = download_checkpoint("experimental", get_model_checkpoint_path)
    except FileNotFoundError as e:
        print(f"  Error: {e}")
        return 1
    
    ckpt = torch.load(experimental_checkpoint, map_location="cpu", weights_only=False)
    
    # Extract metadata using pure function
    metadata = extract_checkpoint_metadata(ckpt)
    
    num_classes = len(metadata.get("species_ids", []))
    new_species = metadata.get("new_species", [])
    prototypes = metadata.get("prototypes", {})
    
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
    
    # Upload checkpoint to GCS as accepted
    print("\n Promoting experimental → accepted (uploading to GCS)...")
    upload_checkpoint(experimental_checkpoint, "accepted", set_model_checkpoint_path)
    print(f"  Checkpoint promoted to accepted!")
    
    # Copy cache
    print("\n Promoting experimental cache → accepted cache...")
    copy_cache("experimental", "accepted")
    
    # Mark species as accepted
    if new_species:
        print("\n Updating in DB database...")
        mark_accepted_in_sqlite(new_species)
    
    # Remove training images
    if new_species:
        print("\n Cleaning up training/new_species folder...")
        for item in new_species:
            if len(item) == 3:
                sid, name, folder = item
            else:
                sid, name = item
                folder = name.lower().replace(" ", "_")
            
            if clear_new_species_folder(folder):
                print(f"  - Removed training/new_species/{folder}/")
    
    # Show stats
    stats = get_cache_stats("accepted")
    
    # Summary
    print("\n" + "=" * 50)
    print("SUCCESS!")
    print("=" * 50)
    accepted_gcs_path = get_model_checkpoint_path("accepted")
    print(f"  Accepted model: gs://{accepted_gcs_path}")
    print(f"  Total classes: {num_classes}")
    print(f"  Feature cache: {stats['total_features']} features from {stats['num_species']} species")
    
    # Show SQLite status
    db_stats = get_database_stats()
    print(f"\n  SQLite Database:")
    print(f"    Species: {db_stats['species']['total']} ({db_stats['species']['added']} user-added)")
    print(f"    Prototypes: {db_stats['prototypes']}")
    
    print(f"\n  Next: Add more species to training/new_species/ and run scripts/add_species.py")
    return 0


if __name__ == "__main__":
    exit(main())

