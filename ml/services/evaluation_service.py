
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

import sys
import json
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
import db
from services.model_service import ModelService
from services.prediction_service import PredictionService
import utils.gcs as gcs_module


def get_fixed_test_set():
    """
    Loads a fixed, stratified test set from JSON if it exists, otherwise builds it and saves to JSON.
    Returns:
        test_images_original: List of (gcs_path, species_id) for original species
        test_images_new: List of (gcs_path, species_id) for new species
    """
    testset_path = Path(__file__).parent / "fixed_test_set.json"
    if testset_path.exists():
        with open(testset_path, "r") as f:
            data = json.load(f)
        return data["original"], data["new"]
    # Build and save if not exists
    client = gcs_module.get_gcs_client()
    bucket = client.bucket(gcs_module.BUCKET_NAME)
    species_map = db.get_species_mapping()
    # Helper to check if original
    def is_original(sid):
        try:
            return db.is_original_species(sid)
        except Exception:
            # Fallback: treat as original if id < 2000000
            return int(sid) < 2000000
    test_images_original = []
    test_images_new = []
    original_species = [sid for sid in species_map if is_original(sid)]
    new_species = [sid for sid in species_map if not is_original(sid)]
    for species_id in original_species:
        prefix = f'plantnet_300K/test/{species_id}/'
        blobs = list(bucket.list_blobs(prefix=prefix))
        for blob in blobs:
            if blob.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                test_images_original.append((blob.name, species_id))
    for species_id in new_species:
        species_name = species_map.get(species_id, '')
        if not species_name:
            continue
        test_prefix = f'training/new_species/{species_name}/test/'
        blobs = list(bucket.list_blobs(prefix=test_prefix))
        if not blobs:
            fallback_prefix = f'training/new_species/{species_name}/'
            blobs = list(bucket.list_blobs(prefix=fallback_prefix))
        for blob in blobs:
            if blob.name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.avif')):
                test_images_new.append((blob.name, species_id))
    with open(testset_path, "w") as f:
        json.dump({"original": test_images_original, "new": test_images_new}, f)
    print(f"Saved fixed test set to {testset_path}")
    return test_images_original, test_images_new


def evaluate_model_on_test_set(version_type: str = None, version_number: int = None) -> dict:
    """
    Evaluate a model deterministically on the fixed, stratified test set.
    Computes and stores separate metrics for original and new species.
    """
    display_name = f"v{version_number}" if version_number else version_type
    if not display_name:
        display_name = "original"
        version_type = "original"
    print(f"\n=== Evaluating {display_name} model (fixed test set) ===")
    test_images_original, test_images_new = get_fixed_test_set()
    if not test_images_original and not test_images_new:
        print("No test images found in GCS")
        return None
    print(f"Found {len(test_images_original)} original and {len(test_images_new)} new species test images")
    ml_dir = Path(__file__).parent.parent
    model_service = ModelService(
        db_module=db,
        gcs_module=gcs_module,
        cache_dir=gcs_module.CACHE_DIR,
        ml_dir=ml_dir,
    )
    model_service.clear_cache()
    if version_number is not None:
        model = model_service.load_model_by_version(version_number)
    else:
        model = model_service.load_model(version_type=version_type)
    prediction_service = PredictionService(model_service)
    species_map = db.get_species_mapping()
    species_id_to_idx = {sid: idx for idx, sid in enumerate(sorted(species_map.keys(), key=lambda x: int(x)))}
    def eval_on_set(test_data):
        y_true, y_pred = [], []
        cache_dir = gcs_module.CACHE_DIR / "test_images"
        cache_dir.mkdir(parents=True, exist_ok=True)
        seen_images = set()  # Track duplicates by filename
        duplicates_skipped = 0
        
        for i, (gcs_path, true_species_id) in enumerate(test_data):
            if i % 20 == 0:
                print(f"Processing {i}/{len(test_data)}")
            try:
                if true_species_id not in species_id_to_idx:
                    continue
                
                # Extract filename to detect duplicates
                filename = Path(gcs_path).name
                if filename in seen_images:
                    duplicates_skipped += 1
                    continue
                seen_images.add(filename)
                
                local_path = cache_dir / filename
                if not local_path.exists():
                    gcs_module.download_from_gcs(gcs_path, local_path)
                img = Image.open(local_path).convert('RGB')
                results = prediction_service.predict(img, top_k=1)
                if results:
                    pred_species_id = results[0].species_id
                    y_true.append(species_id_to_idx[true_species_id])
                    y_pred.append(species_id_to_idx.get(pred_species_id, -1))
            except Exception as e:
                print(f"Error processing {gcs_path}: {e}")
                continue
        
        if duplicates_skipped > 0:
            print(f"  Skipped {duplicates_skipped} duplicate images to avoid skewing accuracy")
        
        return y_true, y_pred
    y_true_orig, y_pred_orig = eval_on_set(test_images_original)
    y_true_new, y_pred_new = eval_on_set(test_images_new)
    def compute_metrics(y_true, y_pred):
        if not y_true:
            return {"accuracy": None, "precision": None, "recall": None, "f1_score": None, "test_size": 0}
        return {
            "accuracy": accuracy_score(y_true, y_pred),
            "precision": precision_score(y_true, y_pred, average='weighted', zero_division=0),
            "recall": recall_score(y_true, y_pred, average='weighted', zero_division=0),
            "f1_score": f1_score(y_true, y_pred, average='weighted', zero_division=0),
            "test_size": len(y_true)
        }
    metrics_orig = compute_metrics(y_true_orig, y_pred_orig)
    metrics_new = compute_metrics(y_true_new, y_pred_new)
    y_true_combined = y_true_orig + y_true_new
    y_pred_combined = y_pred_orig + y_pred_new
    metrics_combined = compute_metrics(y_true_combined, y_pred_combined)
    print(f"\n{display_name} Results:")
    print(f"  [Original species] Accuracy:  {metrics_orig['accuracy']*100 if metrics_orig['accuracy'] is not None else 'N/A'}% | Test size: {metrics_orig['test_size']}")
    print(f"  [New species]      Accuracy:  {metrics_new['accuracy']*100 if metrics_new['accuracy'] is not None else 'N/A'}% | Test size: {metrics_new['test_size']}")
    print(f"  [Combined]         Accuracy:  {metrics_combined['accuracy']*100 if metrics_combined['accuracy'] is not None else 'N/A'}% | Test size: {metrics_combined['test_size']}")
    # Save metrics to DB (store combined for now, can extend schema for split metrics)
    db.save_model_performance(
        version_type=version_type or f"v{version_number}",
        accuracy=metrics_combined['accuracy'] or 0.0,
        precision=metrics_combined['precision'] or 0.0,
        recall=metrics_combined['recall'] or 0.0,
        f1_score=metrics_combined['f1_score'] or 0.0,
        test_size=metrics_combined['test_size'],
        version_number=version_number
    )
    print(f"Saved combined metrics to database")
    return {
        "version_type": display_name,
        "version_number": version_number,
        "metrics_original": metrics_orig,
        "metrics_new": metrics_new,
        "metrics_combined": metrics_combined
    }


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--samples', type=int, default=200, help='Number of test samples')
    parser.add_argument('--version', type=str, default='original', help='Model version to evaluate')
    args = parser.parse_args()
    
    evaluate_model_on_test_set(version_type=args.version, num_samples=args.samples)
