"""Vercel entry point: serves the Silsila Explorer Flask app (app/app.py) as one Python function."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from app import app  # noqa: E402,F401  (Vercel looks for a WSGI object named `app`)
