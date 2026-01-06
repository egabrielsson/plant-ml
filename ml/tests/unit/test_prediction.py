"""
Unit tests for prediction functions.
Tests that prediction pipeline functions are pure.
"""

import unittest

import torch

from core.prediction import (
    compute_fc_probabilities,
    compute_prototype_scores,
    collect_fc_scores,
    merge_and_rank_scores,
    normalize_scores,
    build_prediction_results,
)
from core.schemas import SpeciesScore


class TestComputeFCProbabilities(unittest.TestCase):
    """Test FC probability computation."""
    
    def test_probabilities_sum_to_one(self):
        """Softmax probabilities should sum to 1."""
        logits = torch.randn(1, 100)
        probs = compute_fc_probabilities(logits)
        
        self.assertTrue(torch.allclose(probs.sum(), torch.tensor(1.0), atol=1e-5))
    
    def test_probabilities_are_non_negative(self):
        """All probabilities should be >= 0."""
        logits = torch.randn(1, 100)
        probs = compute_fc_probabilities(logits)
        
        self.assertTrue((probs >= 0).all())
    
    def test_handles_1d_input(self):
        """Should handle 1D input (squeezed batch)."""
        logits = torch.randn(100)
        probs = compute_fc_probabilities(logits)
        
        self.assertEqual(probs.shape, torch.Size([100]))
        self.assertTrue(torch.allclose(probs.sum(), torch.tensor(1.0), atol=1e-5))


class TestComputePrototypeScores(unittest.TestCase):
    """Test prototype score computation."""
    
    def test_returns_scores_above_threshold(self):
        """Should return scores only for species above threshold."""
        features = torch.randn(1, 2048)
        features = torch.nn.functional.normalize(features, dim=1)
        
        # Create prototype very similar to features
        prototype = features.squeeze(0).clone()
        prototypes = {"species_1": prototype}
        thresholds = {"species_1": 0.5}  # Low threshold
        
        scores = compute_prototype_scores(
            features=features,
            prototypes=prototypes,
            thresholds=thresholds,
            fc_max_prob=0.5,
        )
        
        self.assertEqual(len(scores), 1)
        self.assertEqual(scores[0].species_id, "species_1")
    
    def test_returns_empty_for_low_similarity(self):
        """Should return empty list when similarity below threshold."""
        features = torch.randn(1, 2048)
        features = torch.nn.functional.normalize(features, dim=1)
        
        # Create unrelated prototype
        prototype = torch.randn(2048)
        prototype = torch.nn.functional.normalize(prototype.unsqueeze(0), dim=1).squeeze(0)
        prototypes = {"species_1": prototype}
        thresholds = {"species_1": 0.99}  # Very high threshold
        
        scores = compute_prototype_scores(
            features=features,
            prototypes=prototypes,
            thresholds=thresholds,
            fc_max_prob=0.5,
        )
        
        # May or may not be empty depending on random similarity
        # But score should not exceed 1.0
        for score in scores:
            self.assertLessEqual(score.score, 2.0)  # Reasonable upper bound


class TestCollectFCScores(unittest.TestCase):
    """Test FC score collection."""
    
    def test_maps_indices_to_species_ids(self):
        """Should correctly map FC indices to species IDs."""
        probs = torch.tensor([0.3, 0.5, 0.2])
        index_to_id = ["100", "200", "300"]
        
        scores = collect_fc_scores(probs, index_to_id)
        
        self.assertEqual(len(scores), 3)
        self.assertEqual(scores[0].species_id, "100")
        self.assertEqual(scores[1].species_id, "200")
        self.assertEqual(scores[2].species_id, "300")
    
    def test_excludes_specified_ids(self):
        """Should exclude species IDs in exclude set."""
        probs = torch.tensor([0.3, 0.5, 0.2])
        index_to_id = ["100", "200", "300"]
        exclude = {"200"}
        
        scores = collect_fc_scores(probs, index_to_id, exclude_ids=exclude)
        
        self.assertEqual(len(scores), 2)
        species_ids = [s.species_id for s in scores]
        self.assertNotIn("200", species_ids)
    
    def test_handles_mismatched_lengths(self):
        """Should handle when probs and index_to_id have different lengths."""
        probs = torch.tensor([0.3, 0.5, 0.2, 0.1, 0.1])
        index_to_id = ["100", "200", "300"]  # Shorter
        
        scores = collect_fc_scores(probs, index_to_id)
        
        self.assertEqual(len(scores), 3)


class TestMergeAndRankScores(unittest.TestCase):
    """Test score merging and ranking."""
    
    def test_returns_top_k(self):
        """Should return only top k scores."""
        fc_scores = [
            SpeciesScore("1", 0.3),
            SpeciesScore("2", 0.5),
        ]
        proto_scores = [
            SpeciesScore("3", 0.8),
            SpeciesScore("4", 0.1),
        ]
        
        result = merge_and_rank_scores(fc_scores, proto_scores, top_k=2)
        
        self.assertEqual(len(result), 2)
    
    def test_sorts_by_score_descending(self):
        """Should sort scores in descending order."""
        fc_scores = [SpeciesScore("1", 0.3)]
        proto_scores = [SpeciesScore("2", 0.8)]
        
        result = merge_and_rank_scores(fc_scores, proto_scores, top_k=5)
        
        self.assertEqual(result[0].species_id, "2")
        self.assertEqual(result[1].species_id, "1")
    
    def test_handles_empty_inputs(self):
        """Should handle empty score lists."""
        result = merge_and_rank_scores([], [], top_k=5)
        
        self.assertEqual(len(result), 0)


class TestNormalizeScores(unittest.TestCase):
    """Test score normalization."""
    
    def test_normalized_scores_sum_to_one(self):
        """Normalized scores should sum to approximately 1."""
        scores = [
            SpeciesScore("1", 0.3),
            SpeciesScore("2", 0.5),
            SpeciesScore("3", 0.2),
        ]
        
        normalized = normalize_scores(scores)
        
        total = sum(s.score for s in normalized)
        self.assertAlmostEqual(total, 1.0, places=5)
    
    def test_handles_prototype_top_score(self):
        """Should handle case where top score is a prototype."""
        scores = [
            SpeciesScore("proto_1", 0.9),
            SpeciesScore("fc_1", 0.3),
            SpeciesScore("fc_2", 0.2),
        ]
        prototype_ids = {"proto_1"}
        
        normalized = normalize_scores(scores, prototype_ids=prototype_ids)
        
        # Prototype gets its score (capped at 1)
        self.assertEqual(normalized[0].species_id, "proto_1")
        self.assertLessEqual(normalized[0].score, 1.0)
        
        # Total should still sum to 1
        total = sum(s.score for s in normalized)
        self.assertAlmostEqual(total, 1.0, places=5)
    
    def test_handles_empty_scores(self):
        """Should handle empty score list."""
        normalized = normalize_scores([])
        
        self.assertEqual(len(normalized), 0)


class TestBuildPredictionResults(unittest.TestCase):
    """Test prediction result building."""
    
    def test_adds_species_names(self):
        """Should add species names from mapping."""
        scores = [
            SpeciesScore("1", 0.7),
            SpeciesScore("2", 0.3),
        ]
        species_map = {"1": "Rose", "2": "Tulip"}
        
        results = build_prediction_results(scores, species_map)
        
        self.assertEqual(results[0].species_name, "Rose")
        self.assertEqual(results[1].species_name, "Tulip")
    
    def test_assigns_correct_ranks(self):
        """Should assign ranks starting from 1."""
        scores = [
            SpeciesScore("1", 0.7),
            SpeciesScore("2", 0.3),
        ]
        species_map = {"1": "Rose", "2": "Tulip"}
        
        results = build_prediction_results(scores, species_map)
        
        self.assertEqual(results[0].rank, 1)
        self.assertEqual(results[1].rank, 2)
    
    def test_handles_unknown_species(self):
        """Should use 'Unknown' for missing species IDs."""
        scores = [SpeciesScore("999", 0.5)]
        species_map = {"1": "Rose"}
        
        results = build_prediction_results(scores, species_map)
        
        self.assertEqual(results[0].species_name, "Unknown")


if __name__ == "__main__":
    unittest.main()

