import os
from pathlib import Path

import pytest

from tetra_test.adapters.offline import PINS, find_executable

ROOT = Path(__file__).resolve().parents[1]
VECTORS = ROOT / "tests/vectors"


@pytest.fixture
def vectors():
    return VECTORS


@pytest.fixture
def upstreams():
    root = Path(os.getenv("TETRA_UPSTREAM_BUILD", ROOT / ".build/upstream"))
    blockers = []
    for name in PINS:
        _, _, reason = find_executable(name, root)
        if reason:
            blockers.append(f"{name}: {reason}")
    if blockers:
        check = (
            pytest.fail if os.getenv("TETRA_REQUIRE_UPSTREAMS") == "1" else pytest.skip
        )
        check("; ".join(blockers))
    return root
