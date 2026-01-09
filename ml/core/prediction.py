"""
Pure prediction functions.
"""

from typing import Dict, List, Tuple

import torch
import torch.nn.functional as F

from .schemas import SpeciesScore, PredictionResult


def compute_fc_probabilities(
    logits: torch.Tensor,
) -> torch.Tensor:
    """
    Convert FC layer logits to probabilities.
    """
    if logits.dim() == 2:
        logits = logits.squeeze(0)
    return F.softmax(logits, dim=0)


def compute_prototype_scores(
    features: torch.Tensor,
    prototypes: Dict[str, torch.Tensor],
    thresholds: Dict[str, float],
    fc_max_prob: float,
    score_multiplier: float = 2.5,
    min_base_score: float = 0.9,
    margin_scale: float = 0.15,
) -> List[SpeciesScore]:
    """
    Compute scores for prototype-based species.
    """
    scores = []
    
    for species_id, proto in prototypes.items():
        # Ensure prototype is 2D
        if proto.dim() == 1:
            proto = proto.unsqueeze(0)
        
        # Compute similarity
        sim = F.cosine_similarity(features, proto).item()
        threshold = thresholds.get(species_id, 0.3)
        
        if sim > threshold:
            # Score based on margin above threshold
            margin = sim - threshold
            score = min(1.0, margin / margin_scale) * max(fc_max_prob * score_multiplier, min_base_score)
            scores.append(SpeciesScore(species_id=species_id, score=score))
    
    return scores


def collect_fc_scores(
    probabilities: torch.Tensor,
    index_to_species_id: List[str],
    exclude_ids: set = None,
) -> List[SpeciesScore]:
    """
    Collect FC layer scores as SpeciesScore objects.
    """
    exclude_ids = exclude_ids or set()
    scores = []
    
    num_valid = min(len(probabilities), len(index_to_species_id))
    for i in range(num_valid):
        species_id = index_to_species_id[i]
        if species_id not in exclude_ids:
            scores.append(SpeciesScore(
                species_id=species_id,
                score=probabilities[i].item(),
            ))
    
    return scores


def merge_and_rank_scores(
    fc_scores: List[SpeciesScore],
    prototype_scores: List[SpeciesScore],
    top_k: int = 5,
) -> List[SpeciesScore]:
    """
    Merge FC and prototype scores, return top-k.
    """
    all_scores = fc_scores + prototype_scores
    all_scores.sort(key=lambda x: x.score, reverse=True)
    return all_scores[:top_k]


def normalize_scores(
    scores: List[SpeciesScore],
    prototype_ids: set = None,
) -> List[SpeciesScore]:
    """
    Normalize scores to sum to 1.0.
    """
    if not scores:
        return []
    
    prototype_ids = prototype_ids or set()
    top_is_prototype = scores[0].species_id in prototype_ids
    
    if top_is_prototype:
        # Prototype gets its score (capped at 1.0), rest get remaining
        proto_score = scores[0]
        proto_confidence = min(proto_score.score, 1.0)
        remaining = 1.0 - proto_confidence
        
        # Get FC scores only
        fc_scores = [s for s in scores[1:] if s.species_id not in prototype_ids]
        fc_total = sum(s.score for s in fc_scores)
        
        normalized = [SpeciesScore(species_id=proto_score.species_id, score=proto_confidence)]
        
        if fc_total > 0 and remaining > 0:
            for s in fc_scores:
                normalized.append(SpeciesScore(
                    species_id=s.species_id,
                    score=(s.score / fc_total) * remaining,
                ))
        
        return normalized
    else:
        # Standard normalization
        total = sum(s.score for s in scores)
        if total > 0:
            return [SpeciesScore(species_id=s.species_id, score=s.score / total) for s in scores]
        return scores


def build_prediction_results(
    scores: List[SpeciesScore],
    species_map: Dict[str, str],
) -> List[PredictionResult]:
    """
    Build final prediction results with species names.
    """
    results = []
    for i, score in enumerate(scores):
        results.append(PredictionResult(
            rank=i + 1,
            species_id=score.species_id,
            species_name=species_map.get(str(score.species_id), "Unknown"),
            confidence=score.score,
        ))
    return results


def run_prediction_pipeline(
    logits: torch.Tensor,
    features: torch.Tensor,
    index_to_species_id: List[str],
    species_map: Dict[str, str],
    prototypes: Dict[str, torch.Tensor],
    thresholds: Dict[str, float],
    top_k: int = 5,
) -> List[PredictionResult]:
    """
    Complete prediction pipeline - pure function.
    """
    # Convert logits to probabilities
    probs = compute_fc_probabilities(logits)
    
    # Collect FC scores (excluding prototype species)
    prototype_ids = set(prototypes.keys())
    fc_scores = collect_fc_scores(probs, index_to_species_id, exclude_ids=prototype_ids)
    
    # Compute prototype scores
    proto_scores = compute_prototype_scores(
        features=features,
        prototypes=prototypes,
        thresholds=thresholds,
        fc_max_prob=probs.max().item(),
    )
    
    # Merge and rank
    top_scores = merge_and_rank_scores(fc_scores, proto_scores, top_k=top_k)
    
    # Normalize
    normalized = normalize_scores(top_scores, prototype_ids=prototype_ids)
    
    # Build results with names
    results = build_prediction_results(normalized, species_map)
    
    return results

