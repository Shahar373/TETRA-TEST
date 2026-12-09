"""Run the offline parser fuzzer as part of the regression suite."""
import os
import sys

TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                     "tools", "security")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import fuzz_parser


def test_fuzzer_finds_no_safety_violations():
    # Deterministic: a fixed seed and a bounded iteration count keep CI fast.
    assert fuzz_parser.run(iterations=1500, seed=1337) == 0


def test_fuzzer_second_seed():
    assert fuzz_parser.run(iterations=800, seed=424242) == 0
