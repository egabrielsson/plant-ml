import os
from model_loader import load_model, load_species_mapping, load_index_to_species_id, predict_species

if __name__ == "__main__":
    model = load_model()
    species_map = load_species_mapping()
    index_to_id = load_index_to_species_id()
    
    image_path = r"C:\Users\andy_\Documents\testimage\6.jpg" # Acacia dealbata Link
    
    if os.path.exists(image_path):
        predictions = predict_species(image_path, model, species_map, index_to_id, top_k=5)
        print("Top 5 Predictions:\n")
        for pred in predictions:
            print(f"{pred['rank']}. {pred['species_name']} ({pred['species_id']})")
            print(f"   Confidence: {pred['confidence']:.2%}\n")
    else:
        print(f"Image not found: {image_path}")