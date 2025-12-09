import unittest
from model_loader import load_model, load_species_mapping, get_species_name

class TestModelLoader(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        """Load model and species map once for all tests."""
        cls.model = load_model()
        cls.species_map = load_species_mapping()
    
    def test_model_loads(self):
        """Test that model loads successfully."""
        self.assertIsNotNone(self.model)
    
    def test_species_mapping_loads(self):
        """Test that species mapping loads successfully."""
        self.assertIsNotNone(self.species_map)
        self.assertGreater(len(self.species_map), 0)
    
    def test_get_species_name(self):
        """Test getting a species name."""
        # Get first available species ID from the mapping
        first_species_id = list(self.species_map.keys())[0]
        result = get_species_name(first_species_id, self.species_map)
        self.assertNotEqual(result, "Unknown Species")

if __name__ == "__main__":
    unittest.main()