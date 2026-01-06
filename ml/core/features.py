from typing import Tuple

import torch
import torch.nn.functional as F


def extract_features_from_tensor(
    model: torch.nn.Module,
    x: torch.Tensor,
) -> torch.Tensor:
    """
    Extracts features from a ResNet model before the FC layer. Takes the Resnet model and a torch tensor as arguments and returns a tensor of shape (B, 2048)
    """
    x = model.conv1(x)
    x = model.bn1(x)
    x = model.relu(x)
    x = model.maxpool(x)
    x = model.layer1(x)
    x = model.layer2(x)
    x = model.layer3(x)
    x = model.layer4(x)
    x = model.avgpool(x)
    return torch.flatten(x, 1)


def normalize_features(features: torch.Tensor, dim: int = 1) -> torch.Tensor:
    """
    L2-normalize feature vectors function that returns newly normalized features with unit L2 norm
    """
    return F.normalize(features, p=2, dim=dim)


def compute_cosine_similarity(
    features: torch.Tensor,
    prototype: torch.Tensor,
) -> torch.Tensor:
    """
    Compute cosine similarity between features and a prototype.
    """
    # Ensure prototype is 2D for batch computation
    if prototype.dim() == 1:
        prototype = prototype.unsqueeze(0)
    
    # Compute cosine similarity along feature dimension
    return F.cosine_similarity(features, prototype, dim=1)


def compute_discriminative_direction(
    positive_features: torch.Tensor,
    negative_features: torch.Tensor,
) -> Tuple[torch.Tensor, dict]:
    """
    Compute LDA-like discriminative direction between classes.
    """
    pos_norm = normalize_features(positive_features)
    neg_norm = normalize_features(negative_features)
    
    pos_mean = pos_norm.mean(dim=0)
    neg_mean = neg_norm.mean(dim=0)
    
    # Direction that separates the two classes
    diff = pos_mean - neg_mean
    prototype = normalize_features(diff.unsqueeze(0)).squeeze(0)
    
    # Compute similarities for statistics
    pos_sims = (pos_norm @ prototype).numpy()
    neg_sims = (neg_norm @ prototype).numpy()
    
    stats = {
        "pos_min": float(pos_sims.min()),
        "pos_max": float(pos_sims.max()),
        "pos_mean": float(pos_sims.mean()),
        "neg_min": float(neg_sims.min()),
        "neg_max": float(neg_sims.max()),
        "neg_mean": float(neg_sims.mean()),
    }
    
    return prototype, stats


def compute_optimal_threshold(
    positive_similarities: torch.Tensor,
    negative_similarities: torch.Tensor,
) -> Tuple[float, dict]:
    """
    Compute optimal classification threshold and metrics.
    
    Pure function that finds the threshold that best separates
    positive and negative similarity distributions.
    
    Args:
        positive_similarities: Similarity scores for positive samples
        negative_similarities: Similarity scores for negative samples
        
    Returns:
        Tuple of:
        - Optimal threshold value
        - Metrics dict with accuracy, recall, rejection rate
    """
    pos_sims = positive_similarities.numpy() if torch.is_tensor(positive_similarities) else positive_similarities
    neg_sims = negative_similarities.numpy() if torch.is_tensor(negative_similarities) else negative_similarities
    
    # Threshold = midpoint between class means
    pos_mean = float(pos_sims.mean())
    neg_mean = float(neg_sims.mean())
    threshold = (pos_mean + neg_mean) / 2
    
    # Compute metrics
    pos_correct = (pos_sims > threshold).sum()
    neg_correct = (neg_sims <= threshold).sum()
    total = len(pos_sims) + len(neg_sims)
    
    accuracy = (pos_correct + neg_correct) / total
    pos_recall = pos_correct / len(pos_sims)
    neg_rejection = neg_correct / len(neg_sims)
    
    metrics = {
        "threshold": float(threshold),
        "accuracy": float(accuracy),
        "positive_recall": float(pos_recall),
        "negative_rejection": float(neg_rejection),
    }
    
    return threshold, metrics

