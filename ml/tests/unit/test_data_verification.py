"""
Data verification and pipeline validation tests.

These tests verify:
1. Data is actually loaded from the source
2. Data is in the expected schema
3. Assumptions about expected values hold
"""

import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import torch

from core.schemas import (
    SpeciesScore,
    PredictionResult,
    SpeciesInfo,
    ModelCheckpoint,
    validate_species_mapping,
    validate_species_ids,
)
from data.serialization import (
    serialize_tensor,
    deserialize_tensor,
    validate_checkpoint_structure,
    validate_feature_cache_structure,
    extract_model_state,
    extract_checkpoint_metadata,
)


class TestSpeciesScoreSchema(unittest.TestCase):
    """Test SpeciesScore schema validation."""
    
    def test_valid_species_score_creation(self):
        """Valid SpeciesScore should be created successfully."""
        score = SpeciesScore(species_id="123", score=0.85)
        
        self.assertEqual(score.species_id, "123")
        self.assertEqual(score.score, 0.85)
    
    def test_species_id_must_be_string(self):
        """species_id must be a string."""
        with self.assertRaises(ValueError) as ctx:
            SpeciesScore(species_id=123, score=0.5)
        
        self.assertIn("string", str(ctx.exception))
    
    def test_score_must_be_number(self):
        """score must be a number."""
        with self.assertRaises(ValueError) as ctx:
            SpeciesScore(species_id="123", score="high")
        
        self.assertIn("number", str(ctx.exception))


class TestPredictionResultSchema(unittest.TestCase):
    """Test PredictionResult schema validation."""
    
    def test_valid_prediction_result_creation(self):
        """Valid PredictionResult should be created successfully."""
        result = PredictionResult(
            rank=1,
            species_id="100",
            species_name="Rose",
            confidence=0.95,
        )
        
        self.assertEqual(result.rank, 1)
        self.assertEqual(result.species_id, "100")
        self.assertEqual(result.species_name, "Rose")
        self.assertEqual(result.confidence, 0.95)
    
    def test_rank_must_be_positive(self):
        """rank must be >= 1."""
        with self.assertRaises(ValueError) as ctx:
            PredictionResult(rank=0, species_id="1", species_name="Test", confidence=0.5)
        
        self.assertIn("rank", str(ctx.exception))
    
    def test_confidence_must_be_in_range(self):
        """confidence must be in [0, 1]."""
        with self.assertRaises(ValueError):
            PredictionResult(rank=1, species_id="1", species_name="Test", confidence=1.5)
        
        with self.assertRaises(ValueError):
            PredictionResult(rank=1, species_id="1", species_name="Test", confidence=-0.1)
    
    def test_to_dict_produces_correct_format(self):
        """to_dict should produce expected dictionary format."""
        result = PredictionResult(rank=1, species_id="1", species_name="Rose", confidence=0.9)
        
        d = result.to_dict()
        
        self.assertEqual(d["rank"], 1)
        self.assertEqual(d["species_id"], "1")
        self.assertEqual(d["species_name"], "Rose")
        self.assertEqual(d["confidence"], 0.9)


class TestModelCheckpointSchema(unittest.TestCase):
    """Test ModelCheckpoint schema validation."""
    
    def test_valid_version_types(self):
        """Should accept valid version types."""
        for version in ["original", "accepted", "experimental"]:
            ckpt = ModelCheckpoint(version_type=version, checkpoint_path="path/to/model.tar")
            self.assertEqual(ckpt.version_type, version)
    
    def test_invalid_version_type_raises(self):
        """Should reject invalid version types."""
        with self.assertRaises(ValueError) as ctx:
            ModelCheckpoint(version_type="invalid", checkpoint_path="path/to/model.tar")
        
        self.assertIn("version_type", str(ctx.exception))


class TestValidateSpeciesMapping(unittest.TestCase):
    """Test species mapping validation."""
    
    def test_valid_mapping_returns_no_errors(self):
        """Valid mapping should return empty error list."""
        mapping = {
            "1": "Rose",
            "2": "Tulip",
            "100": "Sunflower",
        }
        
        errors = validate_species_mapping(mapping)
        
        self.assertEqual(errors, [])
    
    def test_non_dict_returns_error(self):
        """Non-dict mapping should return error."""
        errors = validate_species_mapping([("1", "Rose")])
        
        self.assertEqual(len(errors), 1)
        self.assertIn("dict", errors[0])
    
    def test_non_string_keys_return_errors(self):
        """Non-string keys should return errors."""
        mapping = {1: "Rose", 2: "Tulip"}
        
        errors = validate_species_mapping(mapping)
        
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("string" in e.lower() for e in errors))
    
    def test_empty_names_return_errors(self):
        """Empty species names should return errors."""
        mapping = {"1": "", "2": "Tulip"}
        
        errors = validate_species_mapping(mapping)
        
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("empty" in e.lower() for e in errors))


class TestValidateSpeciesIds(unittest.TestCase):
    """Test species ID list validation."""
    
    def test_valid_ids_return_no_errors(self):
        """Valid ID list should return empty error list."""
        ids = ["1", "2", "3", "100", "1000"]
        
        errors = validate_species_ids(ids)
        
        self.assertEqual(errors, [])
    
    def test_non_list_returns_error(self):
        """Non-list should return error."""
        errors = validate_species_ids({"1": "Rose"})
        
        self.assertEqual(len(errors), 1)
        self.assertIn("list", errors[0])
    
    def test_count_mismatch_returns_error(self):
        """Count mismatch should return error."""
        ids = ["1", "2", "3"]
        
        errors = validate_species_ids(ids, expected_count=5)
        
        self.assertEqual(len(errors), 1)
        self.assertIn("mismatch", errors[0].lower())
    
    def test_duplicate_ids_return_errors(self):
        """Duplicate IDs should return errors."""
        ids = ["1", "2", "1", "3"]
        
        errors = validate_species_ids(ids)
        
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("duplicate" in e.lower() for e in errors))


class TestTensorSerialization(unittest.TestCase):
    """Test tensor serialization functions."""
    
    def test_roundtrip_preserves_tensor(self):
        """Serialize then deserialize should preserve tensor exactly."""
        original = torch.randn(10, 2048)
        
        serialized = serialize_tensor(original)
        deserialized = deserialize_tensor(serialized)
        
        self.assertTrue(torch.allclose(original, deserialized))
    
    def test_serialization_produces_bytes(self):
        """Serialization should produce bytes."""
        tensor = torch.randn(5, 100)
        
        result = serialize_tensor(tensor)
        
        self.assertIsInstance(result, bytes)
        self.assertGreater(len(result), 0)
    
    def test_preserves_dtype(self):
        """Serialization should preserve tensor dtype."""
        original = torch.randint(0, 100, (5, 5), dtype=torch.int32)
        
        serialized = serialize_tensor(original)
        deserialized = deserialize_tensor(serialized)
        
        self.assertEqual(original.dtype, deserialized.dtype)


class TestCheckpointValidation(unittest.TestCase):
    """Test checkpoint structure validation."""
    
    def test_valid_checkpoint_returns_no_errors(self):
        """Valid checkpoint should return empty error list."""
        checkpoint = {
            "model": {"conv1.weight": torch.randn(64, 3, 7, 7)},
            "species_ids": ["1", "2", "3"],
            "prototypes": {"100": torch.randn(2048)},
            "prototype_thresholds": {"100": 0.5},
        }
        
        errors = validate_checkpoint_structure(checkpoint)
        
        self.assertEqual(errors, [])
    
    def test_missing_model_returns_error(self):
        """Missing model key should return error."""
        checkpoint = {"species_ids": ["1", "2"]}
        
        errors = validate_checkpoint_structure(checkpoint)
        
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("model" in e.lower() for e in errors))
    
    def test_invalid_prototypes_return_errors(self):
        """Non-tensor prototypes should return errors."""
        checkpoint = {
            "model": {"conv1.weight": torch.randn(64, 3, 7, 7)},
            "prototypes": {"100": [1, 2, 3]},  # List instead of tensor
        }
        
        errors = validate_checkpoint_structure(checkpoint)
        
        self.assertGreater(len(errors), 0)
    
    def test_invalid_thresholds_return_errors(self):
        """Non-numeric thresholds should return errors."""
        checkpoint = {
            "model": {"conv1.weight": torch.randn(64, 3, 7, 7)},
            "prototype_thresholds": {"100": "high"},  # String instead of number
        }
        
        errors = validate_checkpoint_structure(checkpoint)
        
        self.assertGreater(len(errors), 0)


class TestFeatureCacheValidation(unittest.TestCase):
    """Test feature cache structure validation."""
    
    def test_valid_cache_returns_no_errors(self):
        """Valid cache should return empty error list."""
        cache = {
            "features": torch.randn(100, 2048),
            "species_ids": ["1"] * 100,
        }
        
        errors = validate_feature_cache_structure(cache)
        
        self.assertEqual(errors, [])
    
    def test_wrong_feature_dimension_returns_error(self):
        """Wrong feature dimension should return error."""
        cache = {
            "features": torch.randn(100, 512),  # Wrong dimension
            "species_ids": ["1"] * 100,
        }
        
        errors = validate_feature_cache_structure(cache)
        
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("2048" in e for e in errors))
    
    def test_count_mismatch_returns_error(self):
        """Mismatched feature/ID counts should return error."""
        cache = {
            "features": torch.randn(100, 2048),
            "species_ids": ["1"] * 50,  # Mismatch
        }
        
        errors = validate_feature_cache_structure(cache)
        
        self.assertGreater(len(errors), 0)
        self.assertTrue(any("mismatch" in e.lower() for e in errors))
    
    def test_empty_cache_is_valid(self):
        """Empty cache (features=None) should be valid."""
        cache = {"features": None, "species_ids": []}
        
        errors = validate_feature_cache_structure(cache)
        
        self.assertEqual(errors, [])


class TestExtractModelState(unittest.TestCase):
    """Test model state extraction."""
    
    def test_extracts_from_model_key(self):
        """Should extract from 'model' key."""
        state = {"conv1.weight": torch.randn(64, 3, 7, 7)}
        checkpoint = {"model": state}
        
        result = extract_model_state(checkpoint)
        
        self.assertEqual(result, state)
    
    def test_extracts_from_model_state_dict_key(self):
        """Should extract from 'model_state_dict' key."""
        state = {"conv1.weight": torch.randn(64, 3, 7, 7)}
        checkpoint = {"model_state_dict": state}
        
        result = extract_model_state(checkpoint)
        
        self.assertEqual(result, state)
    
    def test_extracts_from_raw_state_dict(self):
        """Should detect and return raw state dict."""
        checkpoint = {"conv1.weight": torch.randn(64, 3, 7, 7)}
        
        result = extract_model_state(checkpoint)
        
        self.assertIn("conv1.weight", result)
    
    def test_raises_for_missing_state(self):
        """Should raise KeyError for missing state."""
        checkpoint = {"species_ids": ["1", "2"]}
        
        with self.assertRaises(KeyError):
            extract_model_state(checkpoint)


class TestExtractCheckpointMetadata(unittest.TestCase):
    """Test checkpoint metadata extraction."""
    
    def test_extracts_all_metadata_fields(self):
        """Should extract all expected metadata fields."""
        checkpoint = {
            "model": {},
            "species_ids": ["1", "2"],
            "species_map": {"1": "Rose"},
            "prototypes": {"100": torch.randn(2048)},
            "prototype_thresholds": {"100": 0.5},
            "num_old_classes": 1081,
            "new_species": [("100", "NewPlant")],
        }
        
        metadata = extract_checkpoint_metadata(checkpoint)
        
        self.assertEqual(metadata["species_ids"], ["1", "2"])
        self.assertEqual(metadata["species_map"], {"1": "Rose"})
        self.assertIn("100", metadata["prototypes"])
        self.assertEqual(metadata["prototype_thresholds"]["100"], 0.5)
        self.assertEqual(metadata["num_old_classes"], 1081)
        self.assertEqual(metadata["new_species"], [("100", "NewPlant")])
    
    def test_provides_defaults_for_missing_fields(self):
        """Should provide defaults for missing fields."""
        checkpoint = {"model": {}}
        
        metadata = extract_checkpoint_metadata(checkpoint)
        
        self.assertIsNone(metadata["species_ids"])
        self.assertEqual(metadata["species_map"], {})
        self.assertEqual(metadata["prototypes"], {})
        self.assertEqual(metadata["prototype_thresholds"], {})
        self.assertEqual(metadata["num_old_classes"], 1081)  # Default
        self.assertEqual(metadata["new_species"], [])


if __name__ == "__main__":
    unittest.main()

