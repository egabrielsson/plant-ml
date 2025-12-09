import io
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from PIL import Image

# Import existing ML logic
from model_loader import (
    load_model,
    load_species_mapping,
    load_index_to_species_id,
    predict_species
)

app = FastAPI(title="PlantCare ML API")

# Model loads ONCE at startup
print("Loading model...")
model = load_model()
species_map = load_species_mapping()
index_to_id = load_index_to_species_id()
print("Model loaded — FastAPI ready")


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