"""
Unit tests for transform functions.
Tests that transforms are pure and produce expected outputs.
"""

import unittest

import torch
from PIL import Image

from core.transforms import (
    get_inference_transform,
    get_training_transform,
    validate_transform_params,
    IMAGENET_MEAN,
    IMAGENET_STD,
)


class TestTransformConstants(unittest.TestCase):
    """Test ImageNet normalization constants."""
    
    def test_imagenet_mean_is_tuple(self):
        """ImageNet mean should be a tuple of 3 floats."""
        self.assertIsInstance(IMAGENET_MEAN, tuple)
        self.assertEqual(len(IMAGENET_MEAN), 3)
    
    def test_imagenet_std_is_tuple(self):
        """ImageNet std should be a tuple of 3 floats."""
        self.assertIsInstance(IMAGENET_STD, tuple)
        self.assertEqual(len(IMAGENET_STD), 3)
    
    def test_imagenet_values_in_range(self):
        """ImageNet values should be in valid range."""
        for m in IMAGENET_MEAN:
            self.assertGreaterEqual(m, 0)
            self.assertLessEqual(m, 1)
        for s in IMAGENET_STD:
            self.assertGreater(s, 0)


class TestInferenceTransform(unittest.TestCase):
    """Test inference transform function."""
    
    def setUp(self):
        """Create test image."""
        self.test_image = Image.new("RGB", (640, 480), color="green")
    
    def test_default_transform_produces_correct_shape(self):
        """Default transform should produce (3, 224, 224) tensor."""
        transform = get_inference_transform()
        result = transform(self.test_image)
        
        self.assertIsInstance(result, torch.Tensor)
        self.assertEqual(result.shape, (3, 224, 224))
    
    def test_custom_size_produces_correct_shape(self):
        """Custom size should produce matching tensor dimensions."""
        transform = get_inference_transform(image_size=256)
        result = transform(self.test_image)
        
        self.assertEqual(result.shape, (3, 256, 256))
    
    def test_transform_is_normalized(self):
        """Output should be normalized (not in [0, 1] range)."""
        transform = get_inference_transform()
        result = transform(self.test_image)
        
        # Normalized values can be negative or > 1
        # A purely green image should have negative values in some channels
        # after ImageNet normalization
        self.assertTrue(result.min() < 0 or result.max() > 1)
    
    def test_same_input_produces_same_output(self):
        """Transform should be deterministic (pure function)."""
        transform = get_inference_transform()
        
        result1 = transform(self.test_image)
        result2 = transform(self.test_image)
        
        self.assertTrue(torch.allclose(result1, result2))


class TestTrainingTransform(unittest.TestCase):
    """Test training transform function."""
    
    def setUp(self):
        """Create test image."""
        self.test_image = Image.new("RGB", (300, 400), color="blue")
    
    def test_default_transform_produces_correct_shape(self):
        """Default transform should produce (3, 224, 224) tensor."""
        transform = get_training_transform()
        result = transform(self.test_image)
        
        self.assertEqual(result.shape, (3, 224, 224))
    
    def test_transform_is_deterministic(self):
        """Training transform should be deterministic (no augmentation)."""
        transform = get_training_transform()
        
        result1 = transform(self.test_image)
        result2 = transform(self.test_image)
        
        self.assertTrue(torch.allclose(result1, result2))


class TestValidateTransformParams(unittest.TestCase):
    """Test parameter validation function."""
    
    def test_valid_params_return_true(self):
        """Valid parameters should return True."""
        result = validate_transform_params(
            image_size=224,
            mean=IMAGENET_MEAN,
            std=IMAGENET_STD,
        )
        self.assertTrue(result)
    
    def test_invalid_image_size_raises(self):
        """Invalid image size should raise ValueError."""
        with self.assertRaises(ValueError):
            validate_transform_params(
                image_size=-1,
                mean=IMAGENET_MEAN,
                std=IMAGENET_STD,
            )
    
    def test_invalid_mean_raises(self):
        """Invalid mean should raise ValueError."""
        with self.assertRaises(ValueError):
            validate_transform_params(
                image_size=224,
                mean=(0.5, 0.5),  # Wrong length
                std=IMAGENET_STD,
            )
    
    def test_invalid_std_raises(self):
        """Invalid std (zero value) should raise ValueError."""
        with self.assertRaises(ValueError):
            validate_transform_params(
                image_size=224,
                mean=IMAGENET_MEAN,
                std=(0.0, 0.5, 0.5),  # Zero not allowed
            )


if __name__ == "__main__":
    unittest.main()

