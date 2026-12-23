import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "app"), str(ROOT / "scripts")]


@pytest.fixture(scope="session")
def app_module():
    import app
    return app


@pytest.fixture()
def client(app_module):
    return app_module.app.test_client()
