"""
Data schemas and type definitions for the ML pipeline.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class SpeciesScore:
    """A single species prediction score."""
    species_id: str
    score: float
    
    def __post_init__(self):
        if not isinstance(self.species_id, str):
            raise ValueError(f"species_id must be a string, got {type(self.species_id)}")
        if not isinstance(self.score, (int, float)):
            raise ValueError(f"score must be a number, got {type(self.score)}")


@dataclass
class PredictionResult:
    """A ranked prediction result with species info."""
    rank: int
    species_id: str
    species_name: str
    confidence: float
    
    def __post_init__(self):
        if self.rank < 1:
            raise ValueError(f"rank must be >= 1, got {self.rank}")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be in [0, 1], got {self.confidence}")
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API responses."""
        return {
            "rank": self.rank,
            "species_id": self.species_id,
            "species_name": self.species_name,
            "confidence": self.confidence,
        }


@dataclass  
class SpeciesInfo:
    """Species metadata from database."""
    species_id: str
    species_name: str
    is_original: bool = True
    
    @classmethod
    def from_db_row(cls, row: dict) -> "SpeciesInfo":
        """Create from database row."""
        return cls(
            species_id=str(row["species_id"]),
            species_name=row["species_name"],
            is_original=bool(row.get("is_original", True)),
        )


@dataclass
class ModelCheckpoint:
    """Model checkpoint metadata."""
    version_type: str  # 'original', 'accepted', 'experimental'
    checkpoint_path: Optional[str]
    num_fc_classes: Optional[int] = None
    num_prototypes: Optional[int] = None
    total_species: Optional[int] = None
    
    VALID_VERSION_TYPES = ("original", "accepted", "experimental")
    
    def __post_init__(self):
        if self.version_type not in self.VALID_VERSION_TYPES:
            raise ValueError(
                f"version_type must be one of {self.VALID_VERSION_TYPES}, "
                f"got '{self.version_type}'"
            )


def validate_species_mapping(mapping: Dict[str, str]) -> List[str]:
    """
    Validate species mapping structure.
    """
    errors = []
    
    if not isinstance(mapping, dict):
        errors.append(f"Species mapping must be a dict, got {type(mapping)}")
        return errors
    
    for species_id, species_name in mapping.items():
        if not isinstance(species_id, str):
            errors.append(f"Species ID must be string, got {type(species_id)}: {species_id}")
        if not isinstance(species_name, str):
            errors.append(f"Species name must be string, got {type(species_name)}: {species_name}")
        if not species_name.strip():
            errors.append(f"Species name cannot be empty for ID {species_id}")
    
    return errors


def validate_species_ids(species_ids: List[str], expected_count: Optional[int] = None) -> List[str]:
    """
    Validate species ID list structure.
    """
    errors = []
    
    if not isinstance(species_ids, list):
        errors.append(f"Species IDs must be a list, got {type(species_ids)}")
        return errors
    
    if expected_count is not None and len(species_ids) != expected_count:
        errors.append(
            f"Species ID count mismatch: expected {expected_count}, got {len(species_ids)}"
        )
    
    seen = set()
    for i, sid in enumerate(species_ids):
        if not isinstance(sid, str):
            errors.append(f"Species ID at index {i} must be string, got {type(sid)}")
        if sid in seen:
            errors.append(f"Duplicate species ID at index {i}: {sid}")
        seen.add(sid)
    
    return errors

