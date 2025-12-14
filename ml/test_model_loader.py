import unittest
from model_loader import load_model, load_species_mapping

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

    def test_species_name_lookup(self):
        """Test getting a species name from mapping."""
        first_species_id = list(self.species_map.keys())[0]
        result = self.species_map.get(first_species_id, "Unknown")
        self.assertNotEqual(result, "Unknown")

if __name__ == "__main__":
    unittest.main()