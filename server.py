"""Entry point of the API on Vercel, which does not install the package in `src/`."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from solarsight.api.app import app

__all__ = ["app"]
