import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import pytest  # noqa: E402

from ragdoc import build_index  # noqa: E402


@pytest.fixture(scope="session")
def docs_dir() -> Path:
    return ROOT / "docs_demo"


@pytest.fixture(scope="session")
def index(docs_dir):
    return build_index(docs_dir)
