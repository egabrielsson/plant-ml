"""
Prediction service.
"""

from pathlib import Path
from typing import Dict, List, Optional, Union

import torch
from PIL import Image

from ..core.transforms import get_inference_transform
from ..core.features import extract_features_from_tensor, normalize_features
from ..core.prediction import run_prediction_pipeline
from ..core.schemas import PredictionResult


class PredictionService:
    """
    Service for running predictions.
    
    Handles image loading and delegates to pure functions for logic.
    """
    
    def __init__(self, model_service):
        """
        Initialize prediction service.
        
        Args:
            model_service: ModelService instance for loading model data
        """
        self.model_service = model_service
        self._transform = get_inference_transform()
    
    def predict(
        self,
        image: Union[str, Path, Image.Image],
        top_k: int = 5,
    ) -> List[PredictionResult]:
        """
        Run prediction on an image.
        
        Args:
            image: Path to image or PIL Image
            top_k: Number of top predictions to return
            
        Returns:
            List of PredictionResult
        """
        # Load image if path
        if isinstance(image, (str, Path)):
            pil_image = Image.open(image).convert("RGB")
        else:
            pil_image = image.convert("RGB")
        
        # Transform to tensor
        image_tensor = self._transform(pil_image).unsqueeze(0)
        
        # Load model and data
        model = self.model_service.load_model()
        species_map = self.model_service.load_species_mapping()
        index_to_id = self.model_service.load_index_to_species_id()
        prototypes, thresholds = self.model_service.load_prototypes()
        
        # Run inference
        with torch.no_grad():
            logits = model(image_tensor)
            features = extract_features_from_tensor(model, image_tensor)
            features_norm = normalize_features(features)
        
        # Run prediction pipeline (pure function)
        results = run_prediction_pipeline(
            logits=logits,
            features=features_norm,
            index_to_species_id=index_to_id,
            species_map=species_map,
            prototypes=prototypes,
            thresholds=thresholds,
            top_k=top_k,
        )
        
        return results
    
    def predict_batch(
        self,
        images: List[Union[str, Path, Image.Image]],
        top_k: int = 5,
    ) -> List[List[PredictionResult]]:
        """
        Run prediction on multiple images.
        
        Args:
            images: List of image paths or PIL Images
            top_k: Number of top predictions per image
            
        Returns:
            List of prediction lists (one per image)
        """
        return [self.predict(img, top_k=top_k) for img in images]


def predict_with_loaded_resources(
    pil_image: Image.Image,
    model: torch.nn.Module,
    species_map: Dict[str, str],
    index_to_id: List[str],
    prototypes: Dict[str, torch.Tensor],
    thresholds: Dict[str, float],
    top_k: int = 5,
) -> List[Dict]:
    """
    Predict with pre-loaded resources (for backward compatibility).
    
    This function allows using the new pure functions while maintaining
    the old API for existing code.
    
    Args:
        pil_image: PIL Image to predict
        model: Loaded model
        species_map: Species ID to name mapping
        index_to_id: FC index to species ID mapping
        prototypes: Prototype tensors
        thresholds: Similarity thresholds
        top_k: Number of predictions
        
    Returns:
        List of prediction dicts (old format)
    """
    transform = get_inference_transform()
    image_tensor = transform(pil_image.convert("RGB")).unsqueeze(0)
    
    with torch.no_grad():
        logits = model(image_tensor)
        features = extract_features_from_tensor(model, image_tensor)
        features_norm = normalize_features(features)
    
    results = run_prediction_pipeline(
        logits=logits,
        features=features_norm,
        index_to_species_id=index_to_id,
        species_map=species_map,
        prototypes=prototypes,
        thresholds=thresholds,
        top_k=top_k,
    )
    
    # Convert to old dict format
    return [r.to_dict() for r in results]

