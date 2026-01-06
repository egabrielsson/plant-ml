"""
Unit tests for feature extraction functions.
Tests that feature functions are pure and produce expected outputs.
"""

import unittest

import torch

from core.features import (
    normalize_features,
    compute_cosine_similarity,
    compute_discriminative_direction,
    compute_optimal_threshold,
)


class TestNormalizeFeatures(unittest.TestCase):
    """Test feature normalization function."""
    
    def test_normalized_features_have_unit_norm(self):
        """Normalized features should have L2 norm of 1."""
        features = torch.randn(5, 2048)
        normalized = normalize_features(features)
        
        norms = torch.norm(normalized, dim=1)
        self.assertTrue(torch.allclose(norms, torch.ones(5), atol=1e-5))
    
    def test_normalization_is_pure(self):
        """Same input should produce same output."""
        features = torch.randn(3, 2048)
        
        result1 = normalize_features(features)
        result2 = normalize_features(features)
        
        self.assertTrue(torch.allclose(result1, result2))
    
    def test_batch_normalization_works(self):
        """Should handle batch dimension correctly."""
        features = torch.randn(10, 2048)
        normalized = normalize_features(features)
        
        self.assertEqual(normalized.shape, features.shape)


class TestCosineSimilarity(unittest.TestCase):
    """Test cosine similarity function."""
    
    def test_identical_vectors_have_similarity_one(self):
        """Identical normalized vectors should have similarity 1."""
        features = normalize_features(torch.randn(1, 2048))
        prototype = features.squeeze(0)
        
        similarity = compute_cosine_similarity(features, prototype)
        
        self.assertTrue(torch.allclose(similarity, torch.tensor([1.0]), atol=1e-5))
    
    def test_orthogonal_vectors_have_similarity_zero(self):
        """Orthogonal vectors should have similarity near 0."""
        # Create two orthogonal unit vectors
        v1 = torch.zeros(2048)
        v1[0] = 1.0
        
        v2 = torch.zeros(2048)
        v2[1] = 1.0
        
        similarity = compute_cosine_similarity(v1.unsqueeze(0), v2)
        
        self.assertTrue(torch.allclose(similarity, torch.tensor([0.0]), atol=1e-5))
    
    def test_opposite_vectors_have_similarity_negative_one(self):
        """Opposite vectors should have similarity -1."""
        v1 = normalize_features(torch.randn(1, 2048))
        v2 = -v1.squeeze(0)
        
        similarity = compute_cosine_similarity(v1, v2)
        
        self.assertTrue(torch.allclose(similarity, torch.tensor([-1.0]), atol=1e-5))


class TestDiscriminativeDirection(unittest.TestCase):
    """Test discriminative direction computation."""
    
    def test_returns_normalized_prototype(self):
        """Prototype should be a unit vector."""
        pos = torch.randn(20, 2048)
        neg = torch.randn(50, 2048)
        
        prototype, stats = compute_discriminative_direction(pos, neg)
        
        norm = torch.norm(prototype)
        self.assertTrue(torch.allclose(norm, torch.tensor(1.0), atol=1e-5))
    
    def test_returns_stats_dict(self):
        """Should return stats with expected keys."""
        pos = torch.randn(20, 2048)
        neg = torch.randn(50, 2048)
        
        prototype, stats = compute_discriminative_direction(pos, neg)
        
        expected_keys = ["pos_min", "pos_max", "pos_mean", "neg_min", "neg_max", "neg_mean"]
        for key in expected_keys:
            self.assertIn(key, stats)
    
    def test_separable_data_has_good_stats(self):
        """Well-separated data should have distinct positive/negative means."""
        # Create clearly separated data
        pos = torch.randn(20, 2048) + 2.0  # Shifted positive
        neg = torch.randn(50, 2048) - 2.0  # Shifted negative
        
        prototype, stats = compute_discriminative_direction(pos, neg)
        
        # Positive mean should be higher than negative mean
        self.assertGreater(stats["pos_mean"], stats["neg_mean"])


class TestOptimalThreshold(unittest.TestCase):
    """Test optimal threshold computation."""
    
    def test_returns_threshold_between_means(self):
        """Threshold should be between positive and negative means."""
        pos_sims = torch.tensor([0.8, 0.85, 0.9])
        neg_sims = torch.tensor([0.2, 0.25, 0.3])
        
        threshold, metrics = compute_optimal_threshold(pos_sims, neg_sims)
        
        self.assertGreater(threshold, neg_sims.mean().item())
        self.assertLess(threshold, pos_sims.mean().item())
    
    def test_returns_metrics_dict(self):
        """Should return metrics with expected keys."""
        pos_sims = torch.tensor([0.8, 0.85, 0.9])
        neg_sims = torch.tensor([0.2, 0.25, 0.3])
        
        threshold, metrics = compute_optimal_threshold(pos_sims, neg_sims)
        
        expected_keys = ["threshold", "accuracy", "positive_recall", "negative_rejection"]
        for key in expected_keys:
            self.assertIn(key, metrics)
    
    def test_perfect_separation_gives_perfect_accuracy(self):
        """Perfectly separated data should give 100% accuracy."""
        pos_sims = torch.tensor([0.8, 0.85, 0.9])
        neg_sims = torch.tensor([0.1, 0.15, 0.2])
        
        threshold, metrics = compute_optimal_threshold(pos_sims, neg_sims)
        
        self.assertEqual(metrics["accuracy"], 1.0)
        self.assertEqual(metrics["positive_recall"], 1.0)
        self.assertEqual(metrics["negative_rejection"], 1.0)


if __name__ == "__main__":
    unittest.main()

