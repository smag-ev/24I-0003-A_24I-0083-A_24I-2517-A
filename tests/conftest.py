import os, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
from src.loader import load_master, case_view  # noqa: E402


@pytest.fixture(scope="session")
def master():
    return load_master(os.path.join(ROOT, "data", "cases.xlsx"))


@pytest.fixture(scope="session")
def views(master):
    return {k: case_view(v) for k, v in master.items()}
