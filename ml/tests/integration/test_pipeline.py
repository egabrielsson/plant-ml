"""
Integration tests for the full prediction pipeline.

These tests verify the complete pipeline works end-to-end,
including data loading and prediction.
"""

import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import torch
from PIL import Image

from core.transforms import get_inference_transform
from core.features import extract_features_from_tensor, normalize_features
from core.prediction import run_prediction_pipeline
from core.schemas import PredictionResult


class TestPredictionPipelineIntegration(unittest.TestCase):
    """Integration tests for the prediction pipeline."""
    
    @classmethod
    def setUpClass(cls):
        """Set up test fixtures."""
        # Create a simple mock model for testing
        cls.mock_model = cls._create_mock_model()
        
        # Create test data
        cls.test_image = Image.new("RGB", (224, 224), color="green")
        cls.transform = get_inference_transform()
        
        # Mock species data
        cls.species_map = {
            "1": "Species One",
            "2": "Species Two",
            "3": "Species Three",
        }
        cls.index_to_id = ["1", "2", "3"]
        cls.prototypes = {}
        cls.thresholds = {}
    
    @staticmethod
    def _create_mock_model():
        """Create a minimal mock model for testing."""
        from torchvision import models
        
        model = models.resnet50(weights=None)
        model.fc = torch.nn.Linear(2048, 3)  # 3 classes
        model.eval()
        return model
    
    def test_full_pipeline_returns_results(self):
        """Full pipeline should return PredictionResult list."""
        image_tensor = self.transform(self.test_image).unsqueeze(0)
        
        with torch.no_grad():
            logits = self.mock_model(image_tensor)
            features = extract_features_from_tensor(self.mock_model, image_tensor)
            features_norm = normalize_features(features)
        
        results = run_prediction_pipeline(
            logits=logits,
            features=features_norm,
            index_to_species_id=self.index_to_id,
            species_map=self.species_map,
            prototypes=self.prototypes,
            thresholds=self.thresholds,
            top_k=3,
        )
        
        self.assertIsInstance(results, list)
        self.assertGreater(len(results), 0)
        self.assertIsInstance(results[0], PredictionResult)
    
    def test_pipeline_results_have_correct_structure(self):
        """Pipeline results should have all required fields."""
        image_tensor = self.transform(self.test_image).unsqueeze(0)
        
        with torch.no_grad():
            logits = self.mock_model(image_tensor)
            features = extract_features_from_tensor(self.mock_model, image_tensor)
            features_norm = normalize_features(features)
        
        results = run_prediction_pipeline(
            logits=logits,
            features=features_norm,
            index_to_species_id=self.index_to_id,
            species_map=self.species_map,
            prototypes=self.prototypes,
            thresholds=self.thresholds,
            top_k=3,
        )
        
        for result in results:
            self.assertIsInstance(result.rank, int)
            self.assertIsInstance(result.species_id, str)
            self.assertIsInstance(result.species_name, str)
            self.assertIsInstance(result.confidence, float)
    
    def test_pipeline_confidences_sum_to_one(self):
        """Pipeline confidences should sum to approximately 1."""
        image_tensor = self.transform(self.test_image).unsqueeze(0)
        
        with torch.no_grad():
            logits = self.mock_model(image_tensor)
            features = extract_features_from_tensor(self.mock_model, image_tensor)
            features_norm = normalize_features(features)
        
        results = run_prediction_pipeline(
            logits=logits,
            features=features_norm,
            index_to_species_id=self.index_to_id,
            species_map=self.species_map,
            prototypes=self.prototypes,
            thresholds=self.thresholds,
            top_k=3,
        )
        
        total_confidence = sum(r.confidence for r in results)
        self.assertAlmostEqual(total_confidence, 1.0, places=5)
    
    def test_pipeline_ranks_are_sequential(self):
        """Pipeline ranks should be sequential starting from 1."""
        image_tensor = self.transform(self.test_image).unsqueeze(0)
        
        with torch.no_grad():
            logits = self.mock_model(image_tensor)
            features = extract_features_from_tensor(self.mock_model, image_tensor)
            features_norm = normalize_features(features)
        
        results = run_prediction_pipeline(
            logits=logits,
            features=features_norm,
            index_to_species_id=self.index_to_id,
            species_map=self.species_map,
            prototypes=self.prototypes,
            thresholds=self.thresholds,
            top_k=3,
        )
        
        for i, result in enumerate(results):
            self.assertEqual(result.rank, i + 1)
    
    def test_pipeline_with_prototypes(self):
        """Pipeline should handle prototype-based species."""
        image_tensor = self.transform(self.test_image).unsqueeze(0)
        
        # Create a prototype that matches the image features
        with torch.no_grad():
            features = extract_features_from_tensor(self.mock_model, image_tensor)
            features_norm = normalize_features(features)
            
            # Create prototype from the features themselves (will match perfectly)
            prototype = features_norm.squeeze(0).clone()
        
        prototypes = {"999": prototype}
        thresholds = {"999": 0.5}
        species_map = {**self.species_map, "999": "Prototype Species"}
        
        with torch.no_grad():
            logits = self.mock_model(image_tensor)
        
        results = run_prediction_pipeline(
            logits=logits,
            features=features_norm,
            index_to_species_id=self.index_to_id,
            species_map=species_map,
            prototypes=prototypes,
            thresholds=thresholds,
            top_k=5,
        )
        
        # The prototype species should be in results
        species_ids = [r.species_id for r in results]
        self.assertIn("999", species_ids)


class TestTransformPipelineIntegration(unittest.TestCase):
    """Test transform pipeline works with real images."""
    
    def test_transform_pipeline_handles_various_image_sizes(self):
        """Transform should handle various input image sizes."""
        transform = get_inference_transform()
        
        sizes = [(100, 100), (640, 480), (1920, 1080), (50, 200)]
        
        for width, height in sizes:
            with self.subTest(size=(width, height)):
                img = Image.new("RGB", (width, height), color="blue")
                tensor = transform(img)
                
                self.assertEqual(tensor.shape, (3, 224, 224))
    
    def test_transform_pipeline_handles_different_color_modes(self):
        """Transform should handle different PIL color modes."""
        transform = get_inference_transform()
        
        # RGB
        rgb_img = Image.new("RGB", (100, 100), color="red")
        rgb_tensor = transform(rgb_img)
        self.assertEqual(rgb_tensor.shape, (3, 224, 224))
        
        # RGBA (needs conversion)
        rgba_img = Image.new("RGBA", (100, 100), color="red")
        rgba_tensor = transform(rgba_img.convert("RGB"))
        self.assertEqual(rgba_tensor.shape, (3, 224, 224))
        
        # L (grayscale, needs conversion)
        gray_img = Image.new("L", (100, 100), color=128)
        gray_tensor = transform(gray_img.convert("RGB"))
        self.assertEqual(gray_tensor.shape, (3, 224, 224))


class TestFeatureExtractionIntegration(unittest.TestCase):
    """Test feature extraction with real model."""
    
    @classmethod
    def setUpClass(cls):
        """Create mock model."""
        from torchvision import models
        
        cls.model = models.resnet50(weights=None)
        cls.model.fc = torch.nn.Linear(2048, 100)
        cls.model.eval()
    
    def test_feature_extraction_produces_correct_dimension(self):
        """Feature extraction should produce 2048-dim vectors."""
        input_tensor = torch.randn(1, 3, 224, 224)
        
        with torch.no_grad():
            features = extract_features_from_tensor(self.model, input_tensor)
        
        self.assertEqual(features.shape, (1, 2048))
    
    def test_feature_extraction_is_deterministic(self):
        """Same input should produce same features."""
        input_tensor = torch.randn(1, 3, 224, 224)
        
        with torch.no_grad():
            features1 = extract_features_from_tensor(self.model, input_tensor)
            features2 = extract_features_from_tensor(self.model, input_tensor)
        
        self.assertTrue(torch.allclose(features1, features2))
    
    def test_batch_feature_extraction(self):
        """Should handle batch inputs."""
        batch_tensor = torch.randn(4, 3, 224, 224)
        
        with torch.no_grad():
            features = extract_features_from_tensor(self.model, batch_tensor)
        
        self.assertEqual(features.shape, (4, 2048))


if __name__ == "__main__":
    unittest.main()

