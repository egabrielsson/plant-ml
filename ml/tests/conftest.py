"""
Pytest configuration and fixtures.
"""

import sys
from pathlib import Path

import pytest

# Add ml directory to path for imports
ML_DIR = Path(__file__).parent.parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

