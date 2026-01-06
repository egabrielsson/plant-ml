"""
Unit tests for schema dataclasses.
Tests that schemas enforce correct data types and constraints.
"""

import unittest

from core.schemas import (
    SpeciesScore,
    PredictionResult,
    SpeciesInfo,
    ModelCheckpoint,
)


class TestSpeciesInfo(unittest.TestCase):
    """Test SpeciesInfo dataclass."""
    
    def test_basic_creation(self):
        """Should create SpeciesInfo with basic fields."""
        info = SpeciesInfo(species_id="123", species_name="Rose")
        
        self.assertEqual(info.species_id, "123")
        self.assertEqual(info.species_name, "Rose")
        self.assertTrue(info.is_original)  # Default
    
    def test_from_db_row(self):
        """Should create from database row dict."""
        row = {
            "species_id": 456,  # Int from DB
            "species_name": "Tulip",
            "is_original": 0,  # SQLite stores as int
        }
        
        info = SpeciesInfo.from_db_row(row)
        
        self.assertEqual(info.species_id, "456")  # Converted to string
        self.assertEqual(info.species_name, "Tulip")
        self.assertFalse(info.is_original)  # Converted to bool
    
    def test_from_db_row_handles_missing_is_original(self):
        """Should handle missing is_original field."""
        row = {
            "species_id": "789",
            "species_name": "Daisy",
        }
        
        info = SpeciesInfo.from_db_row(row)
        
        self.assertTrue(info.is_original)  # Default


class TestPredictionResultConversion(unittest.TestCase):
    """Test PredictionResult conversion methods."""
    
    def test_to_dict_includes_all_fields(self):
        """to_dict should include all fields."""
        result = PredictionResult(
            rank=2,
            species_id="100",
            species_name="Sunflower",
            confidence=0.75,
        )
        
        d = result.to_dict()
        
        self.assertIn("rank", d)
        self.assertIn("species_id", d)
        self.assertIn("species_name", d)
        self.assertIn("confidence", d)
    
    def test_to_dict_is_json_serializable(self):
        """to_dict should produce JSON-serializable output."""
        import json
        
        result = PredictionResult(
            rank=1,
            species_id="1",
            species_name="Test",
            confidence=0.5,
        )
        
        # Should not raise
        json_str = json.dumps(result.to_dict())
        self.assertIsInstance(json_str, str)


class TestSpeciesScoreComparison(unittest.TestCase):
    """Test SpeciesScore behavior for sorting/comparison."""
    
    def test_can_be_sorted_by_score(self):
        """SpeciesScore list should be sortable by score."""
        scores = [
            SpeciesScore("1", 0.3),
            SpeciesScore("2", 0.8),
            SpeciesScore("3", 0.5),
        ]
        
        sorted_scores = sorted(scores, key=lambda x: x.score, reverse=True)
        
        self.assertEqual(sorted_scores[0].species_id, "2")
        self.assertEqual(sorted_scores[1].species_id, "3")
        self.assertEqual(sorted_scores[2].species_id, "1")
    
    def test_integer_score_is_accepted(self):
        """Integer scores should be accepted."""
        score = SpeciesScore("1", 1)
        
        self.assertEqual(score.score, 1)


if __name__ == "__main__":
    unittest.main()

