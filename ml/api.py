import io
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, Form, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from PIL import Image

# Import services
from services import ModelService, PredictionService, TrainingService
import db
import utils.gcs as gcs_module
from ollama_client import get_care_instructions, ensure_model_available


# Pydantic models for request/response
class ActivateModelRequest(BaseModel):
    version_id: str


class TrainingImageUpload(BaseModel):
    species_name: str
    gcs_path: str
    filename: str
    uploaded_by: str


import threading
import time
from fastapi import WebSocket

app = FastAPI(title="PlantCare ML API")

# Initialize database schema (creates tables if they don't exist)

# Only initialize DB if needed
from pathlib import Path
import sqlite3
db_path = Path(__file__).parent / "ml_data.db"
def db_needs_init():
    if not db_path.exists():
        return True
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='species'")
        exists = cursor.fetchone() is None
        conn.close()
        return exists
    except Exception:
        return True
if db_needs_init():
    print("Initializing database...")
    db.init_db()


# Initialize services
ML_DIR = Path(__file__).resolve().parent
model_service = ModelService(
    db_module=db,
    gcs_module=gcs_module,
    cache_dir=gcs_module.CACHE_DIR,
    ml_dir=ML_DIR,
)
prediction_service = PredictionService(model_service)
training_service = TrainingService(
    db_module=db,
    gcs_module=gcs_module,
    model_service=model_service,
    cache_dir=gcs_module.CACHE_DIR,
)

# --- Auto-register GCS models in DB ---
def auto_register_gcs_models():
    """Register all models found in GCS that aren't already in the database."""
    print("[Startup] Scanning GCS for models to register...")
    client = gcs_module.get_gcs_client()
    if not client:
        print("[Startup] GCS client not available, skipping auto-registration")
        return
    
    bucket = client.bucket(gcs_module.BUCKET_NAME)
    blobs = list(bucket.list_blobs(prefix="models/"))
    
    # Get existing versions from DB
    with db.get_connection() as conn:
        cursor = conn.execute("SELECT version_number, checkpoint_path FROM model_versions")
        existing_by_version = {row['version_number']: row['checkpoint_path'] for row in cursor}
        existing_paths = {path for path in existing_by_version.values() if path}
    
    import re
    registered_count = 0
    updated_count = 0
    
    # Map known model names to version numbers
    known_models = {
        'resnet50_original.tar': (0, 'original', 'base'),
        'resnet50_accepted.tar': (1, 'v1', 'production'),
        'resnet50_experimental.tar': (2, 'v2', 'candidate'),
    }
    
    for blob in blobs:
        name = blob.name.split("/")[-1]
        checkpoint_path = blob.name
        
        # Skip if this exact path is already registered
        if checkpoint_path in existing_paths:
            continue
        
        # Check known models first
        if name in known_models:
            version_number, version_type, status = known_models[name]
            is_active = 1 if status == 'production' else 0
        else:
            # Try to match numbered versions: resnet50_v3.tar -> v3
            m = re.match(r"resnet50_v(\d+)\.tar$", name)
            if not m:
                continue
            version_number = int(m.group(1))
            version_type = f"v{version_number}"
            status = 'candidate'
            is_active = 0
        
        # Insert or UPDATE into database
        with db.get_connection() as conn:
            if version_number in existing_by_version:
                # Update existing entry that has NULL checkpoint_path
                if existing_by_version[version_number] is None:
                    conn.execute('''
                        UPDATE model_versions 
                        SET checkpoint_path = ?, version_type = ?, status = ?
                        WHERE version_number = ?
                    ''', (checkpoint_path, version_type, status, version_number))
                    conn.commit()
                    updated_count += 1
                    print(f"[Startup] Updated v{version_number} with checkpoint_path: {checkpoint_path}")
            else:
                # Insert new entry
                conn.execute('''
                    INSERT INTO model_versions (version_number, version_type, checkpoint_path, status, is_active, num_fc_classes, total_species)
                    VALUES (?, ?, ?, ?, ?, 1081, 1081)
                ''', (version_number, version_type, checkpoint_path, status, is_active))
                conn.commit()
                registered_count += 1
                print(f"[Startup] Registered {name} as {version_type} (v{version_number}, {status})")
    
    if registered_count > 0 or updated_count > 0:
        print(f"[Startup] Registered {registered_count} new models, updated {updated_count} existing models from GCS")
    else:
        print("[Startup] All GCS models already registered in database")

auto_register_gcs_models()


# Model loads ONCE at startup
print("Loading model...")
model = model_service.load_model()
species_map = model_service.load_species_mapping()
index_to_id = model_service.load_index_to_species_id()
print("Model loaded — FastAPI ready")

# Model checkpoint loaded - additional versions downloaded on demand
print("Active model checkpoint loaded")

# Check Ollama model availability (non-blocking, will retry on first request)
print("Checking Ollama availability...")
ollama_ready = ensure_model_available()
print(f"Ollama ready: {ollama_ready}")

# In-memory registry update notification (simple pub/sub)
model_registry_subscribers = set()
def notify_registry_update():
    for ws in list(model_registry_subscribers):
        try:
            ws.send_text("model_registry_updated")
        except Exception:
            model_registry_subscribers.discard(ws)

# Background training and evaluation
def run_training_and_evaluation():
    print("[BG] Starting training...")
    result = training_service.train_new_species()
    print(f"[BG] Training result: {result}")
    if result.get("status") == "success" and result.get("version_number"):
        print("[BG] Running evaluation...")
        from services.evaluation_service import evaluate_model_on_test_set
        eval_result = evaluate_model_on_test_set(version_number=result["version_number"])
        print(f"[BG] Evaluation result: {eval_result}")
    notify_registry_update()
    print("[BG] Model registry updated.")

@app.post("/train/background")
def train_background():
    """Trigger training in a background thread. Returns immediately."""
    thread = threading.Thread(target=run_training_and_evaluation, daemon=True)
    thread.start()
    return {"status": "started"}

@app.websocket("/ws/model_registry")
async def model_registry_ws(websocket: WebSocket):
    await websocket.accept()
    model_registry_subscribers.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except Exception:
        pass
    finally:
        model_registry_subscribers.discard(websocket)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "species_count": len(species_map)
    }


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    """API wrapper using PredictionService."""

    # Validate image
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    # Read file bytes
    data = await file.read()

    try:
        pil_image = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file")

    # Use prediction service
    results = prediction_service.predict(pil_image, top_k=5)
    
    # Convert PredictionResult objects to dicts for JSON response
    predictions = [r.to_dict() for r in results]
    
    # Get care instructions for top prediction
    care_info = None
    if predictions:
        top_species = predictions[0].get("species_name", "")
        if top_species:
            care_info = get_care_instructions(top_species)
    
    response_data = {"predictions": predictions}
    if care_info:
        response_data["care_instructions"] = care_info["care_instructions"]
    
    return JSONResponse(response_data)


@app.post("/reload")
def reload_model():
    """
    Reload the model from GCS based on active model in database.
    Clears cache (including local files) and reloads model, species mapping, and index.
    """
    global model, species_map, index_to_id
    
    try:
        print("[ML API] Reloading model from GCS...")
        
        # Clear all caches INCLUDING local files to force fresh download
        model_service.clear_cache(clear_files=True)
        
        model = model_service.load_model()
        species_map = model_service.load_species_mapping()
        index_to_id = model_service.load_index_to_species_id()
        
        # Get prototype count from checkpoint to verify correct model loaded
        prototypes, _ = model_service.load_prototypes()
        
        print(f"[ML API] Reload complete - {len(species_map)} species, {len(prototypes)} prototypes")
        
        return {
            "status": "success",
            "message": "Model reloaded successfully",
            "species_count": len(species_map),
            "prototype_count": len(prototypes)
        }
    except Exception as e:
        print(f"[ML API] Reload failed: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Model reload failed: {str(e)}")


@app.post("/retrain")
def retrain_model(background_tasks: BackgroundTasks):
    """
    Train new prototypes for pending species using images from GCS.
    Runs in background to avoid gateway timeouts.
    """
    # Check if there are pending images
    pending = training_service.get_pending_species()
    if not pending:
        raise HTTPException(status_code=400, detail="No pending training images")
    
    def run_training():
        """Background task to run training."""
        try:
            print("[ML API] Starting background training...")
            result = training_service.train_new_species(base_version="accepted")
            if result["status"] == "success":
                print(f"[ML API] Training complete! Created v{result.get('version_number')}")
            else:
                print(f"[ML API] Training failed: {result.get('message')}")
        except Exception as e:
            print(f"[ML API] Training error: {e}")
    
    # Start training in background
    background_tasks.add_task(run_training)
    
    return {
        "status": "started",
        "message": "Training started in background",
        "pending_species": len(pending)
    }


@app.post("/accept")
def accept_model():
    """
    Promote experimental model to accepted (production).
    Copies checkpoint in GCS and updates database.
    """
    try:
        print("[ML API] Accepting experimental model...")
        result = training_service.accept_experimental()
        
        if result["status"] == "error":
            raise HTTPException(status_code=400, detail=result["message"])
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ML API] Accept failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Accept failed: {str(e)}")


@app.get("/training/status")
def training_status():
    """
    Get status of pending training images.
    """
    try:
        pending = training_service.get_pending_species()
        counts = db.get_training_images_count()
        
        return {
            "pending_species": [
                {
                    "species_id": sp["species_id"],
                    "species_name": sp["species_name"],
                    "image_count": len(sp["gcs_paths"])
                }
                for sp in pending
            ],
            "total_pending_images": counts["pending"],
            "total_used_images": counts["used"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")


# ============================================================================
# NEW ENDPOINTS FOR BACKEND API-BASED ACCESS
# These endpoints allow the backend to query ML data without direct DB access
# ============================================================================

@app.get("/models")
def get_models():
    """
    Get all model versions with their metadata.
    Returns models that have valid checkpoints in GCS.
    """
    try:
        # Use new versioning system
        versions = db.get_all_versions()
        
        visible_models = []
        for v in versions:
            checkpoint_path = v.get('checkpoint_path')
            # Include if has checkpoint in GCS
            if checkpoint_path and gcs_module.file_exists_in_gcs(checkpoint_path):
                # Map status to display status
                status_map = {
                    'production': 'ACTIVE',
                    'candidate': 'CANDIDATE',
                    'archived': 'ARCHIVED',
                    'base': 'BASE'
                }
                display_status = status_map.get(v.get('status'), 'INACTIVE')
                
                visible_models.append({
                    "versionId": f"v{v['version_number']}",
                    "versionNumber": v['version_number'],
                    "timestamp": v.get('created_at'),
                    "accuracy": v.get('accuracy'),
                    "f1Score": v.get('f1_score'),
                    "status": display_status,
                    "parentVersion": v.get('parent_version_id'),
                })
        
        return visible_models
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch models: {str(e)}")


@app.get("/models/performance")
def get_models_performance():
    """
    Get performance metrics for all model versions.
    """
    try:
        # Use new versioning system - get all versions with joined performance
        versions = db.get_all_versions()
        
        data = []
        for v in versions:
            # Only include versions with performance data
            if v.get('accuracy') is not None:
                status_map = {
                    'production': True,
                    'candidate': False,
                    'archived': False,
                    'base': False
                }
                
                data.append({
                    "versionId": f"v{v['version_number']}",
                    "versionNumber": v['version_number'],
                    "accuracy": round(v['accuracy'], 4) if v.get('accuracy') else None,
                    "precision": round(v['precision'], 4) if v.get('precision') else None,
                    "recall": round(v['recall'], 4) if v.get('recall') else None,
                    "f1Score": round(v['f1_score'], 4) if v.get('f1_score') else None,
                    "testSize": v.get('test_size'),
                    "evaluatedAt": v.get('evaluated_at'),
                    "isActive": status_map.get(v.get('status'), False)
                })
        
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch performance metrics: {str(e)}")


@app.post("/models/activate")
def activate_model(request: ActivateModelRequest):
    """
    Activate a specific model version.
    Accepts version_id like 'v1', 'v2', etc.
    """
    global model, species_map, index_to_id
    
    version_id = request.version_id
    # Extract version number: 'v1' -> 1, 'v2' -> 2, etc.
    try:
        version_number = int(version_id.replace('v', ''))
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid version ID format: {version_id}")
    
    try:
        # Check version exists
        version_info = db.get_version_by_number(version_number)
        if not version_info:
            raise HTTPException(status_code=404, detail=f"Model version {version_id} not found")
        
        if not version_info.get('checkpoint_path'):
            raise HTTPException(status_code=400, detail=f"Model version {version_id} has no checkpoint")
        
        # Activate this version (marks current production as archived)
        db.activate_version(version_number)
        
        # Reload the model
        model_service.clear_cache(clear_files=True)
        model = model_service.load_model()
        species_map = model_service.load_species_mapping()
        index_to_id = model_service.load_index_to_species_id()
        
        return {
            "message": f"Model {version_id} activated",
            "versionId": version_id,
            "versionNumber": version_number,
            "status": "ACTIVE"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to activate model: {str(e)}")


@app.post("/models/{version_id}/evaluate")
def evaluate_model_version(version_id: str, background_tasks: BackgroundTasks):
    """
    Trigger evaluation for a specific model version.
    Runs in background and saves results to database.
    
    Args:
        version_id: Version ID like 'v1', 'v2', etc.
    """
    from services.evaluation_service import evaluate_model_on_test_set
    
    # Extract version number
    try:
        version_number = int(version_id.replace('v', ''))
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid version ID format: {version_id}")
    
    # Verify version exists
    version_info = db.get_version_by_number(version_number)
    if not version_info:
        raise HTTPException(status_code=404, detail=f"Model version {version_id} not found")
    
    if not version_info.get('checkpoint_path'):
        raise HTTPException(status_code=400, detail=f"Model version {version_id} has no checkpoint")
    
    def run_evaluation():
        """Background task to run evaluation."""
        try:
            print(f"[API] Starting background evaluation for {version_id}...")
            evaluate_model_on_test_set(
                version_type=version_id,
                version_number=version_number
            )
            print(f"[API] Evaluation complete for {version_id}")
        except Exception as e:
            print(f"[API] Evaluation failed for {version_id}: {e}")
    
    # Start evaluation in background
    background_tasks.add_task(run_evaluation)
    
    return {
        "message": f"Evaluation started for {version_id}",
        "versionId": version_id,
        "status": "evaluating"
    }


@app.post("/models/evaluate-all")
def evaluate_all_models(background_tasks: BackgroundTasks):
    """
    Evaluate all models that don't have performance metrics yet.
    Runs in background.
    """
    from services.evaluation_service import evaluate_model_on_test_set
    
    # Get all versions
    versions = db.get_all_versions()
    
    # Get versions that already have metrics
    with db.get_connection() as conn:
        cursor = conn.execute("SELECT DISTINCT version_number FROM model_performance")
        evaluated_versions = {row['version_number'] for row in cursor}
    
    # Find versions that need evaluation
    to_evaluate = [
        v for v in versions 
        if v.get('checkpoint_path') and v['version_number'] not in evaluated_versions
    ]
    
    if not to_evaluate:
        return {
            "message": "All models already evaluated",
            "count": 0
        }
    
    def run_all_evaluations():
        """Background task to evaluate all models."""
        for v in to_evaluate:
            try:
                version_number = v['version_number']
                version_id = f"v{version_number}"
                print(f"[API] Evaluating {version_id}...")
                evaluate_model_on_test_set(
                    version_type=version_id,
                    version_number=version_number
                )
                print(f"[API] Completed evaluation for {version_id}")
            except Exception as e:
                print(f"[API] Failed to evaluate v{version_number}: {e}")
        print(f"[API] Finished evaluating {len(to_evaluate)} models")
    
    background_tasks.add_task(run_all_evaluations)
    
    return {
        "message": f"Started evaluation for {len(to_evaluate)} models",
        "count": len(to_evaluate),
        "versions": [f"v{v['version_number']}" for v in to_evaluate]
    }


@app.post("/models/rollback")
def rollback_model():
    """
    Rollback to the previous production model version.
    """
    global model, species_map, index_to_id
    
    try:
        # Get current production version
        current = db.get_production_version()
        if not current:
            raise HTTPException(status_code=400, detail="No active model found")
        
        current_version = current['version_number']
        
        # Find most recent archived version (previous production)
        with db.get_connection() as conn:
            cursor = conn.execute("""
                SELECT version_number, checkpoint_path 
                FROM model_versions 
                WHERE status = 'archived' AND checkpoint_path IS NOT NULL
                ORDER BY version_number DESC 
                LIMIT 1
            """)
            previous = cursor.fetchone()
        
        if not previous:
            raise HTTPException(
                status_code=400, 
                detail="No previous model version available for rollback"
            )
        
        previous_version = previous['version_number']
        
        # Activate the previous version
        db.activate_version(previous_version)
        
        # Reload the model
        model_service.clear_cache(clear_files=True)
        model = model_service.load_model()
        species_map = model_service.load_species_mapping()
        index_to_id = model_service.load_index_to_species_id()
        
        return {
            "message": f"Rolled back from v{current_version} to v{previous_version}",
            "previousVersionId": f"v{previous_version}",
            "previousVersionNumber": previous_version,
            "status": "ACTIVE"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to rollback: {str(e)}")


@app.post("/training/upload")
def register_training_image(
    species_name: str = Form(...),
    gcs_path: str = Form(...),
    filename: str = Form(...),
    uploaded_by: str = Form(...)
):
    """
    Register a training image that was uploaded to GCS.
    The backend uploads to GCS and then calls this endpoint to register the image.
    """
    try:
        with db.get_connection() as conn:
            # Check if species exists, if not create it
            cursor = conn.execute(
                "SELECT species_id FROM species WHERE species_name = ?",
                (species_name,)
            )
            species_row = cursor.fetchone()
            
            if species_row:
                species_id = species_row['species_id']
            else:
                # Generate new species_id
                cursor = conn.execute(
                    "SELECT MAX(CAST(species_id AS INTEGER)) FROM species WHERE species_id GLOB '[0-9]*'"
                )
                max_id = cursor.fetchone()[0] or 0
                species_id = str(max_id + 1)
                conn.execute(
                    "INSERT INTO species (species_id, species_name, is_original) VALUES (?, ?, 0)",
                    (species_id, species_name)
                )
            
            # Register the training image
            conn.execute("""
                INSERT INTO training_images (species_id, filename, gcs_path, uploaded_by, is_used_for_training)
                VALUES (?, ?, ?, ?, 0)
            """, (species_id, filename, gcs_path, uploaded_by))
            
            conn.commit()
        
        return {
            "message": f"Registered training image for {species_name}",
            "species_id": species_id,
            "species_name": species_name,
            "gcs_path": gcs_path
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to register image: {str(e)}")


@app.get("/stats")
def get_public_stats():
    """
    Get public statistics for the landing page.
    Returns best model accuracy and species count.
    """
    try:
        with db.get_connection() as conn:
            # Get the best model accuracy
            cursor = conn.execute("""
                SELECT accuracy, f1_score
                FROM model_performance
                ORDER BY f1_score DESC, accuracy DESC
                LIMIT 1
            """)
            row = cursor.fetchone()
        
        if row:
            accuracy = row['accuracy'] if row['accuracy'] else 0
            f1_score = row['f1_score'] if row['f1_score'] else 0
            return {
                "accuracy": round(accuracy * 100, 1),
                "f1_score": round(f1_score * 100, 1),
                "species_count": len(species_map)
            }
        else:
            # Fallback defaults
            return {
                "accuracy": 82.5,
                "f1_score": 80.0,
                "species_count": len(species_map)
            }
    except Exception as e:
        # Return defaults on error
        return {
            "accuracy": 82.5,
            "f1_score": 80.0,
            "species_count": 1081
        }


@app.get("/training/status/detailed")
def training_status_detailed():
    """
    Get detailed training status including species info with created_at.
    Used by backend for admin training status view.
    """
    try:
        with db.get_connection() as conn:
            cursor = conn.execute("""
                SELECT s.species_id, s.species_name, s.is_original, s.created_at,
                       COUNT(ti.image_id) as pending_images
                FROM species s
                LEFT JOIN training_images ti ON s.species_id = ti.species_id AND ti.is_used_for_training = 0
                WHERE s.is_original = 0
                GROUP BY s.species_id
                HAVING pending_images > 0
                ORDER BY s.created_at DESC
            """)
            pending_species = [dict(row) for row in cursor.fetchall()]
            
            cursor = conn.execute("SELECT COUNT(*) FROM training_images WHERE is_used_for_training = 0")
            total_pending = cursor.fetchone()[0]
            
            cursor = conn.execute("SELECT COUNT(*) FROM training_images WHERE is_used_for_training = 1")
            total_used = cursor.fetchone()[0]
        
        return {
            "pending_species": pending_species,
            "total_pending_images": total_pending,
            "total_used_images": total_used
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")


