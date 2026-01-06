"""
Pure image transformation functions.
"""

from typing import Tuple

import torchvision.transforms as T


# ImageNet normalization constants
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def get_inference_transform(
    image_size: int = 224,
    mean: Tuple[float, float, float] = IMAGENET_MEAN,
    std: Tuple[float, float, float] = IMAGENET_STD,
) -> T.Compose:
    """
    Get the standard inference transform for plant images.
    """
    return T.Compose([
        T.Resize((image_size, image_size)),
        T.ToTensor(),
        T.Normalize(mean=mean, std=std),
    ])


def get_training_transform(
    image_size: int = 224,
    crop_size: int = 224,
    mean: Tuple[float, float, float] = IMAGENET_MEAN,
    std: Tuple[float, float, float] = IMAGENET_STD,
) -> T.Compose:
    """
    Get the training transform with resize and center crop.
    """
    return T.Compose([
        T.Resize(image_size + 32),  # Resize slightly larger
        T.CenterCrop(crop_size),
        T.ToTensor(),
        T.Normalize(mean=mean, std=std),
    ])


def validate_transform_params(
    image_size: int,
    mean: Tuple[float, float, float],
    std: Tuple[float, float, float],
) -> bool:
    """
    Validate transform parameters.
    """
    if not isinstance(image_size, int) or image_size <= 0:
        raise ValueError(f"image_size must be positive int, got {image_size}")
    
    if not isinstance(mean, tuple) or len(mean) != 3:
        raise ValueError(f"mean must be tuple of 3 floats, got {mean}")
    
    if not isinstance(std, tuple) or len(std) != 3:
        raise ValueError(f"std must be tuple of 3 floats, got {std}")
    
    for i, (m, s) in enumerate(zip(mean, std)):
        if not isinstance(m, (int, float)) or not 0 <= m <= 1:
            raise ValueError(f"mean[{i}] must be in [0, 1], got {m}")
        if not isinstance(s, (int, float)) or s <= 0:
            raise ValueError(f"std[{i}] must be > 0, got {s}")
    
    return True

