import json
import torch
import torchvision.transforms as transforms
from pathlib import Path
from torchvision import models
from PIL import Image


def load_model():
    """Load the trained ResNet50 model."""
    model = models.resnet50(weights=None)
    
    # Modify the final layer to match the checkpoint (1081 classes)
    num_classes = 1081
    model.fc = torch.nn.Linear(model.fc.in_features, num_classes)
    
    # Load the checkpoint
    checkpoint_path = Path(__file__).parent / "models" / "resnet50_weights_best_acc.tar"
    checkpoint = torch.load(checkpoint_path, map_location='cpu')
    
    if 'model' in checkpoint:
        model.load_state_dict(checkpoint['model'])
    elif 'state_dict' in checkpoint:
        model.load_state_dict(checkpoint['state_dict'])
    else:
        model.load_state_dict(checkpoint)
    
    model.eval()
    return model

def load_species_mapping():
    """Load the plant species ID to name mapping."""
    mapping_path = Path(__file__).parent / "models" / "plantnet300K_species_id_2_name.json"
    
    with open(mapping_path, 'r') as f:
        species_map = json.load(f)
    
    return species_map

def load_index_to_species_id():
    """Load mapping from model output index (0-1080) to species ID."""
    # Create a list of species IDs sorted by their position in the JSON
    mapping_path = Path(__file__).parent / "models" / "plantnet300K_species_id_2_name.json"
    
    with open(mapping_path, 'r') as f:
        species_map = json.load(f)
    
    # Convert to sorted list of species IDs
    index_to_id = sorted(species_map.keys())
    return index_to_id

def get_species_name(species_id, species_map):
    """Convert species ID to readable name"""
    return species_map.get(str(species_id), "Unknown Species")

def predict_species(model, species_map, index_to_id, pil_image, top_k=5):
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225]
        )
    ])

    image_tensor = transform(pil_image).unsqueeze(0)

    with torch.no_grad():
        output = model(image_tensor)
        probabilities = torch.nn.functional.softmax(output, dim=1)
        top_probs, top_classes = torch.topk(probabilities, top_k)

    predictions = []
    for i in range(top_k):
        class_index = top_classes[0][i].item()
        confidence = float(top_probs[0][i].item())
        species_id = index_to_id[class_index]
        species_name = species_map.get(str(species_id), "Unknown Species")

        predictions.append({
            "rank": i+1,
            "species_id": species_id,
            "species_name": species_name,
            "confidence": confidence
        })

    return predictions