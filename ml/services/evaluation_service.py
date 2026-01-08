
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
import db
from services.model_service import ModelService
from services.prediction_service import PredictionService
import utils.gcs as gcs_module


def get_test_images_from_gcs(num_samples: int = 200):
    """Get test images directly from GCS based on species table."""
    species_map = db.get_species_mapping()
    species_ids = list(species_map.keys())
    
    client = gcs_module.get_gcs_client()
    bucket = client.bucket(gcs_module.BUCKET_NAME)
    
    test_images = []
    images_per_species = max(1, num_samples // min(50, len(species_ids)))
    
    for species_id in species_ids[:50]:
        prefix = f'plantnet_300K/test/{species_id}/'
        blobs = list(bucket.list_blobs(prefix=prefix, max_results=images_per_species))
        
        for blob in blobs:
            if blob.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                test_images.append((blob.name, species_id))
                if len(test_images) >= num_samples:
                    return test_images
    
    return test_images


def evaluate_model_on_test_set(version_type: str, num_samples: int = 200):
    """Evaluate a model on test images from GCS."""
    
    print(f"\n=== Evaluating {version_type} model ===")
    
    print(f"Loading {num_samples} test images from GCS...")
    test_data = get_test_images_from_gcs(num_samples)
    
    if not test_data:
        print("No test images found in GCS")
        return
    
    print(f"Found {len(test_data)} test images")
    
    ml_dir = Path(__file__).parent.parent
    model_service = ModelService(
        db_module=db,
        gcs_module=gcs_module,
        cache_dir=gcs_module.CACHE_DIR,
        ml_dir=ml_dir,
    )
    
    model_service.clear_cache()
    model = model_service.load_model(version_type=version_type)
    prediction_service = PredictionService(model_service)
    
    species_map = db.get_species_mapping()
    species_id_to_idx = {sid: idx for idx, sid in enumerate(sorted(species_map.keys(), key=lambda x: int(x)))}
    
    y_true = []
    y_pred = []
    
    cache_dir = gcs_module.CACHE_DIR / "test_images"
    cache_dir.mkdir(parents=True, exist_ok=True)
    
    for i, (gcs_path, true_species_id) in enumerate(test_data):
        if i % 20 == 0:
            print(f"Processing {i}/{len(test_data)}")
        
        try:
            if true_species_id not in species_id_to_idx:
                continue
            
            local_path = cache_dir / Path(gcs_path).name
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
    
    if len(y_true) == 0:
        print("No valid predictions made")
        return
    
    accuracy = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, average='weighted', zero_division=0)
    recall = recall_score(y_true, y_pred, average='weighted', zero_division=0)
    f1 = f1_score(y_true, y_pred, average='weighted', zero_division=0)
    
    print(f"\n{version_type} Results:")
    print(f"  Accuracy:  {accuracy*100:.1f}%")
    print(f"  Precision: {precision*100:.1f}%")
    print(f"  Recall:    {recall*100:.1f}%")
    print(f"  F1-Score:  {f1*100:.1f}%")
    print(f"  Test size: {len(y_true)}")
    
    db.save_model_performance(
        version_type=version_type,
        accuracy=accuracy,
        precision=precision,
        recall=recall,
        f1_score=f1,
        test_size=len(y_true)
    )
    
    print(f"Saved metrics to database")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--samples', type=int, default=200, help='Number of test samples')
    parser.add_argument('--version', type=str, default='original', help='Model version to evaluate')
    args = parser.parse_args()
    
    evaluate_model_on_test_set(version_type=args.version, num_samples=args.samples)
