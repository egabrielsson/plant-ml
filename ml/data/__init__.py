"""
Data access layer
"""

from .serialization import serialize_tensor, deserialize_tensor

__all__ = [
    "serialize_tensor",
    "deserialize_tensor",
]

