import os, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
from src import loader  # noqa: E402

DATA = os.environ.get("LIFELINE_DATA", os.path.join(ROOT, "data", "master_release_v1"))
PLAN = loader.plan(DATA, int(os.environ.get("LIFELINE_SEED", 24)), int(os.environ.get("LIFELINE_N", 12)))
S_IDS, M_IDS, L_IDS = PLAN["sample"]["S"], PLAN["sample"]["M"], PLAN["sample"]["L"]
TRAP = PLAN["traps"]


@pytest.fixture(scope="session")
def master():
    return loader.load_cases(DATA, PLAN["ids"])


@pytest.fixture(scope="session")
def views(master):
    return {k: loader.case_view(v) for k, v in master.items()}
