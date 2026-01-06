"""
Pure serialization functions.
"""

import io
from typing import Any, Dict, List

import torch


def serialize_tensor(tensor: torch.Tensor) -> bytes:
    """
    Serialize a PyTorch tensor to bytes.
    """
    buffer = io.BytesIO()
    torch.save(tensor, buffer)
    return buffer.getvalue()


def deserialize_tensor(data: bytes) -> torch.Tensor:
    """
    Deserialize bytes back to a PyTorch tensor.
    """
    buffer = io.BytesIO(data)
    return torch.load(buffer, map_location="cpu", weights_only=False)


def validate_checkpoint_structure(checkpoint: Dict[str, Any]) -> List[str]:
    """
    Validate checkpoint dictionary structure.
    """
    errors = []
    
    if not isinstance(checkpoint, dict):
        return [f"Checkpoint must be a dict, got {type(checkpoint)}"]
    
    # Check for model weights
    model_key = None
    for key in ["model", "model_state_dict"]:
        if key in checkpoint:
            model_key = key
            break
    
    if model_key is None:
        errors.append("Checkpoint missing 'model' or 'model_state_dict' key")
    elif not isinstance(checkpoint[model_key], dict):
        errors.append(f"Model state must be a dict, got {type(checkpoint[model_key])}")
    
    # Check species_ids if present
    if "species_ids" in checkpoint:
        ids = checkpoint["species_ids"]
        if not isinstance(ids, list):
            errors.append(f"species_ids must be a list, got {type(ids)}")
    
    # Check prototypes if present
    if "prototypes" in checkpoint:
        protos = checkpoint["prototypes"]
        if not isinstance(protos, dict):
            errors.append(f"prototypes must be a dict, got {type(protos)}")
        else:
            for sid, proto in protos.items():
                if not isinstance(proto, torch.Tensor):
                    errors.append(f"prototype for {sid} must be tensor, got {type(proto)}")
    
    # Check thresholds if present
    if "prototype_thresholds" in checkpoint:
        thresholds = checkpoint["prototype_thresholds"]
        if not isinstance(thresholds, dict):
            errors.append(f"prototype_thresholds must be a dict, got {type(thresholds)}")
        else:
            for sid, thresh in thresholds.items():
                if not isinstance(thresh, (int, float)):
                    errors.append(f"threshold for {sid} must be number, got {type(thresh)}")
    
    return errors


def validate_feature_cache_structure(cache: Dict[str, Any]) -> List[str]:
    """
    Validate feature cache dictionary structure.
    """
    errors = []
    
    if not isinstance(cache, dict):
        return [f"Feature cache must be a dict, got {type(cache)}"]
    
    # Check features
    if "features" in cache and cache["features"] is not None:
        features = cache["features"]
        if not isinstance(features, torch.Tensor):
            errors.append(f"features must be tensor, got {type(features)}")
        elif features.dim() != 2:
            errors.append(f"features must be 2D tensor, got {features.dim()}D")
        elif features.size(1) != 2048:
            errors.append(f"features must have dim 2048, got {features.size(1)}")
    
    # Check species_ids
    if "species_ids" in cache:
        ids = cache["species_ids"]
        if not isinstance(ids, list):
            errors.append(f"species_ids must be a list, got {type(ids)}")
        
        # Check consistency
        if "features" in cache and cache["features"] is not None:
            features = cache["features"]
            if len(ids) != features.size(0):
                errors.append(
                    f"Mismatch: {len(ids)} species_ids but {features.size(0)} features"
                )
    
    return errors


def extract_model_state(checkpoint: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract model state dict from checkpoint.
    """
    for key in ["model", "model_state_dict"]:
        if key in checkpoint:
            return checkpoint[key]
    
    # If the checkpoint itself looks like a state dict
    if "conv1.weight" in checkpoint or "layer1.0.conv1.weight" in checkpoint:
        return checkpoint
    
    raise KeyError("No model state found in checkpoint")


def extract_checkpoint_metadata(checkpoint: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract metadata from checkpoint.
    """
    return {
        "species_ids": checkpoint.get("species_ids"),
        "species_map": checkpoint.get("species_map", {}),
        "prototypes": checkpoint.get("prototypes", {}),
        "prototype_thresholds": checkpoint.get("prototype_thresholds", {}),
        "num_old_classes": checkpoint.get("num_old_classes", 1081),
        "new_species": checkpoint.get("new_species", []),
    }

