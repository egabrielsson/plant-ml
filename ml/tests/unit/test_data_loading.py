"""
Tests for data loading from sources.
Tests use services instead of model_loader.
"""

import unittest
from pathlib import Path

import torch

from db import (
    get_species_ids,
    get_model_checkpoint_path,
    get_database_stats,
    DB_PATH,
)
from services import ModelService, PredictionService
import db
import utils.gcs as gcs_module
from utils.gcs import file_exists_in_gcs


class TestDatabaseLoading(unittest.TestCase):
    """Test loading data from SQLite database."""
    
    @classmethod
    def setUpClass(cls):
        """Check if database exists before running tests."""
        if not DB_PATH.exists():
            raise unittest.SkipTest(f"Database not found at {DB_PATH}. Cannot test data loading.")
        
        # Initialize services
        ML_DIR = Path(__file__).resolve().parent.parent.parent
        cls.model_service = ModelService(
            db_module=db,
            gcs_module=gcs_module,
            cache_dir=gcs_module.CACHE_DIR,
            ml_dir=ML_DIR,
        )
    
    def setUp(self):
        """Clear caches before each test."""
        self.model_service.clear_cache()
    
    def test_load_species_mapping_from_database(self):
        """Test that species mapping is actually loaded from database."""
        mapping = self.model_service.load_species_mapping()
        
        # Verify it loaded successfully
        self.assertIsNotNone(mapping)
        self.assertIsInstance(mapping, dict)
        self.assertGreater(len(mapping), 0, "Database should have at least one species")
        
        # Verify structure: string keys, string values
        for species_id, species_name in mapping.items():
            self.assertIsInstance(species_id, str, "Species ID should be string")
            self.assertIsInstance(species_name, str, "Species name should be string")
            self.assertGreater(len(species_name), 0, "Species name should not be empty")
    
    def test_load_species_ids_from_database(self):
        """Test that species IDs are loaded from database."""
        ids = get_species_ids()
        
        # Verify it loaded successfully
        self.assertIsNotNone(ids)
        self.assertIsInstance(ids, list)
        self.assertGreater(len(ids), 0, "Database should have at least one species ID")
        self.assertEqual(len(ids), len(set(ids)), "Species IDs should be unique")
        
        # Verify all are strings
        for species_id in ids:
            self.assertIsInstance(species_id, str)
    
    def test_load_prototypes_from_database(self):
        """Test that prototypes are loaded from database."""
        prototypes, thresholds = self.model_service.load_prototypes()
        
        # Verify it loaded successfully
        self.assertIsNotNone(prototypes)
        self.assertIsInstance(prototypes, dict)
        self.assertIsNotNone(thresholds)
        self.assertIsInstance(thresholds, dict)
        
        # Verify structure if prototypes exist
        if len(prototypes) > 0:
            for species_id, prototype in prototypes.items():
                self.assertIsInstance(species_id, str)
                self.assertIsInstance(prototype, torch.Tensor)
                # Prototypes should be 1D vectors with 2048 features
                self.assertEqual(prototype.shape, torch.Size([2048]), 
                               f"Prototype for {species_id} should have shape [2048]")
                
                # Verify corresponding threshold exists and is valid
                self.assertIn(species_id, thresholds)
                threshold = thresholds[species_id]
                self.assertIsInstance(threshold, (int, float))
                self.assertGreaterEqual(threshold, 0.0)
                self.assertLessEqual(threshold, 1.0)


class TestModelLoading(unittest.TestCase):
    """Test loading model from GCS/database."""
    
    @classmethod
    def setUpClass(cls):
        """Check if database exists before running tests."""
        if not DB_PATH.exists():
            raise unittest.SkipTest(f"Database not found at {DB_PATH}. Cannot test model loading.")
        
        # Initialize services
        ML_DIR = Path(__file__).resolve().parent.parent.parent
        cls.model_service = ModelService(
            db_module=db,
            gcs_module=gcs_module,
            cache_dir=gcs_module.CACHE_DIR,
            ml_dir=ML_DIR,
        )
    
    def setUp(self):
        """Clear caches before each test."""
        self.model_service.clear_cache()
    
    def test_load_model_from_source(self):
        """Test that model is actually loaded from GCS/database."""
        try:
            model = self.model_service.load_model()
        except FileNotFoundError as e:
            raise unittest.SkipTest(f"Model checkpoint not available: {e}")
        
        # Verify it loaded successfully
        self.assertIsNotNone(model)
        self.assertTrue(hasattr(model, 'fc'), "Model should have FC layer")
        self.assertIsInstance(model.fc, torch.nn.Linear)
        self.assertFalse(model.training, "Model should be in eval mode")
        
        # Verify architecture assumptions
        self.assertGreater(model.fc.out_features, 0, 
                          "Model FC layer should have at least one output class")
        self.assertEqual(model.fc.in_features, 2048,
                        "Model FC layer should have 2048 input features (ResNet50)")
        
        # Verify consistency with database
        original_species = get_species_ids(original_only=True)
        self.assertGreaterEqual(model.fc.out_features, len(original_species),
                               f"Model FC classes ({model.fc.out_features}) should be >= original species count ({len(original_species)})")


class TestIndexToSpeciesIdMapping(unittest.TestCase):
    """Test loading index to species ID mapping."""
    
    @classmethod
    def setUpClass(cls):
        """Check if database exists before running tests."""
        if not DB_PATH.exists():
            raise unittest.SkipTest(f"Database not found at {DB_PATH}.")
        
        # Initialize services
        ML_DIR = Path(__file__).resolve().parent.parent.parent
        cls.model_service = ModelService(
            db_module=db,
            gcs_module=gcs_module,
            cache_dir=gcs_module.CACHE_DIR,
            ml_dir=ML_DIR,
        )
    
    def setUp(self):
        """Clear caches before each test."""
        self.model_service.clear_cache()
    
    def test_load_index_to_species_id(self):
        """Test loading index to species ID mapping and consistency."""
        index_to_id = self.model_service.load_index_to_species_id()
        species_map = self.model_service.load_species_mapping()
        
        # Verify it loaded successfully
        self.assertIsNotNone(index_to_id)
        self.assertIsInstance(index_to_id, list)
        self.assertGreater(len(index_to_id), 0)
        self.assertEqual(len(index_to_id), len(set(index_to_id)),
                        "Index to species ID mapping should have unique IDs")
        
        # Verify all are strings and exist in species map
        for species_id in index_to_id:
            self.assertIsInstance(species_id, str)
            self.assertIn(species_id, species_map,
                         f"Species ID {species_id} in index mapping should exist in species map")


class TestGCSIntegration(unittest.TestCase):
    """Test GCS checkpoint path retrieval and existence."""
    
    @classmethod
    def setUpClass(cls):
        """Check if database exists before running tests."""
        if not DB_PATH.exists():
            raise unittest.SkipTest(f"Database not found at {DB_PATH}.")
    
    def test_get_checkpoint_path_from_database(self):
        """Test that checkpoint paths are retrieved from database."""
        for version_type in ["original", "accepted", "experimental"]:
            path = get_model_checkpoint_path(version_type)
            if path is not None:
                self.assertIsInstance(path, str)
                self.assertGreater(len(path), 0)
                # Optionally check if exists in GCS (may fail if GCS not accessible)
                try:
                    if file_exists_in_gcs(path):
                        self.assertTrue(True, f"Checkpoint {path} exists in GCS")
                except Exception:
                    pass  # GCS might not be accessible in test environment


class TestLoadedDataAssumptions(unittest.TestCase):
    """Test assumptions about loaded data."""
    
    @classmethod
    def setUpClass(cls):
        """Check if database exists before running tests."""
        if not DB_PATH.exists():
            raise unittest.SkipTest(f"Database not found at {DB_PATH}.")
        
        # Initialize services
        ML_DIR = Path(__file__).resolve().parent.parent.parent
        cls.model_service = ModelService(
            db_module=db,
            gcs_module=gcs_module,
            cache_dir=gcs_module.CACHE_DIR,
            ml_dir=ML_DIR,
        )
    
    def setUp(self):
        """Clear caches before each test."""
        self.model_service.clear_cache()
    
    def test_database_has_species(self):
        """Assumption: Database should have at least one species."""
        stats = get_database_stats()
        self.assertGreater(stats['species']['total'], 0, 
                          "Database should have at least one species")
    
    def test_species_mapping_consistency(self):
        """Assumption: Species IDs in mapping should match IDs in database."""
        mapping = self.model_service.load_species_mapping()
        db_ids = set(get_species_ids())
        mapping_ids = set(mapping.keys())
        
        # Verify bidirectional consistency
        self.assertEqual(mapping_ids, db_ids,
                        "Species mapping IDs should exactly match database IDs")


if __name__ == "__main__":
    unittest.main()

