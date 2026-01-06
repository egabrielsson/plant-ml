"""
Initialization file for core ML logic containing pure functions for transforms, features, and prediction.
"""

from .transforms import (
    get_inference_transform,
    get_training_transform,
    IMAGENET_MEAN,
    IMAGENET_STD,
)
from .features import (
    extract_features_from_tensor,
    normalize_features,
)
from .prediction import (
    compute_fc_probabilities,
    compute_prototype_scores,
    merge_and_rank_scores,
    normalize_scores,
)
from .schemas import PredictionResult, SpeciesScore

__all__ = [
    "get_inference_transform",
    "get_training_transform",
    "IMAGENET_MEAN",
    "IMAGENET_STD",
    "extract_features_from_tensor",
    "normalize_features",
    "compute_fc_probabilities",
    "compute_prototype_scores",
    "merge_and_rank_scores",
    "normalize_scores",
    "PredictionResult",
    "SpeciesScore",
]

