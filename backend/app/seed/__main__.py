"""Allows `python -m app.seed` and `python -m app.seed --reset`."""
import sys

from .run import seed

seed(reset="--reset" in sys.argv)
