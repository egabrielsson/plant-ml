import io
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from PIL import Image

# Import services
from services import ModelService, PredictionService
import db
import utils.gcs as gcs_module
from ollama_client import get_care_instructions, ensure_model_available

app = FastAPI(title="PlantCare ML API")

# Initialize services
ML_DIR = Path(__file__).resolve().parent
model_service = ModelService(
    db_module=db,
    gcs_module=gcs_module,
    cache_dir=gcs_module.CACHE_DIR,
    ml_dir=ML_DIR,
)
prediction_service = PredictionService(model_service)

# Model loads ONCE at startup
print("Loading model...")
model = model_service.load_model()
species_map = model_service.load_species_mapping()
index_to_id = model_service.load_index_to_species_id()
print("Model loaded — FastAPI ready")

# Pre-cache all model checkpoints to avoid GCS download delays during switching
print("Pre-caching model checkpoints...")
try:
    for version in ["original", "accepted", "experimental"]:
        try:
            checkpoint_path = model_service.get_checkpoint_path(version_type=version)
            print(f"  ✓ {version}: {checkpoint_path.name}")
        except FileNotFoundError:
            print(f"  ✗ {version}: not found (will be downloaded on demand)")
except Exception as e:
    print(f"Warning: Pre-caching failed: {e}")

# Check Ollama model availability (non-blocking, will retry on first request)
print("Checking Ollama availability...")
ollama_ready = ensure_model_available()
print(f"Ollama ready: {ollama_ready}")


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
async def reload_model(request: dict = None):
    """Reload the model from database (after activate/rollback).
    Accepts optional version_type in request body for smart cache invalidation.
    """
    global model, species_map, index_to_id
    
    try:
        # Extract version_type from request if provided
        version_type = None
        if request and isinstance(request, dict):
            version_type = request.get("version_type")
        
        print(f"[ML API] Reloading model (version: {version_type})...")
        
        # Smart cache clearing - only clears if version changed
        cache_cleared = model_service.clear_cache(version_type=version_type)
        
        if not cache_cleared:
            print("[ML API] Same version already loaded, no reload needed")
            return {
                "status": "success",
                "message": "Model already loaded (no change)",
                "species_count": len(species_map),
                "cache_cleared": False
            }
        
        # Load model with version_type if specified
        model = model_service.load_model(version_type=version_type)
        species_map = model_service.load_species_mapping()
        index_to_id = model_service.load_index_to_species_id()
        
        print(f"[ML API] Reload complete - {len(species_map)} species loaded")
        
        return {
            "status": "success",
            "message": "Model reloaded successfully",
            "species_count": len(species_map),
            "version": version_type,
            "cache_cleared": True
        }
    except Exception as e:
        print(f"[ML API] Reload failed: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Model reload failed: {str(e)}")

