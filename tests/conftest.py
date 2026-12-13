"""Gemeinsame Fixtures: das Mini-Haus (Handbeispiel), an dem jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rma_scenario import MINI_BUDGET, MINI_KLASSEN  # noqa: E402


@pytest.fixture
def mini():
    """(Klassen, Budget) des Mini-Hauses: Dämmung, Fenster, Heizung; Budget 5. Optimum 14 (von Hand: (3,9) + (1,2) + (1,3))."""
    return [(list(ws), list(ps)) for ws, ps in MINI_KLASSEN], MINI_BUDGET
