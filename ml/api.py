import io
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from PIL import Image

# Import existing ML logic
from model_loader import (
    load_model,
    load_species_mapping,
    load_index_to_species_id,
    predict_species,
    clear_cache
)
from ollama_client import get_care_instructions, ensure_model_available

app = FastAPI(title="PlantCare ML API")

# Model loads ONCE at startup
print("Loading model...")
model = load_model()
species_map = load_species_mapping()
index_to_id = load_index_to_species_id()
print("Model loaded — FastAPI ready")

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
    """API wrapper around existing `predict_species` function."""

    # Validate image
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    # Read file bytes
    data = await file.read()

    try:
        pil_image = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file")

    # Call existing prediction logic
    results = predict_species(
        model=model,
        species_map=species_map,
        index_to_id=index_to_id,
        pil_image=pil_image,
        top_k=5
    )
    return JSONResponse({"predictions": results})


@app.post("/reload")
def reload_model():
    """
    Reload the model from database (after activate/rollback).
    Clears cache and reloads model, species mapping, and index.
    """
    global model, species_map, index_to_id
    
    try:
        print("[ML API] Reloading model from database...")
        clear_cache()
        model = load_model()
        species_map = load_species_mapping()
        index_to_id = load_index_to_species_id()
        print(f"[ML API] Reload complete - {len(species_map)} species loaded")
        
        return {
            "status": "success",
            "message": "Model reloaded successfully",
            "species_count": len(species_map)
        }
    except Exception as e:
        print(f"[ML API] Reload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Model reload failed: {str(e)}")

    # Get care instructions for top prediction
    care_info = None
    if results:
        top_species = results[0].get("species_name", "")
        if top_species:
            care_info = get_care_instructions(top_species)

    response_data = {"predictions": results}
    if care_info:
        response_data["care_instructions"] = care_info["care_instructions"]

    return JSONResponse(response_data)

