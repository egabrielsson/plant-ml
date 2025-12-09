import os
from PIL import Image
from model_loader import load_model, load_species_mapping, load_index_to_species_id, predict_species

if __name__ == "__main__":
    # Load model and mappings
    model = load_model()
    species_map = load_species_mapping()
    index_to_id = load_index_to_species_id()
    
    # Path to test image
    image_path = "data/test_images/3.jpg"
    
    if os.path.exists(image_path):
        # Open the image as PIL
        pil_image = Image.open(image_path).convert("RGB")
        
        # Get predictions
        predictions = predict_species(model, species_map, index_to_id, pil_image, top_k=5)
        
        # Print top 5 predictions
        print("Top 5 Predictions:\n")
        for pred in predictions:
            print(f"{pred['rank']}. {pred['species_name']} ({pred['species_id']})")
            print(f"   Confidence: {pred['confidence']:.2%}\n")
    else:
        print(f"Image not found: {image_path}")
