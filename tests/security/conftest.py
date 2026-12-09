import os
import sys

# Make the tools/security package importable and expose paths.
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TOOLS = os.path.join(ROOT, "tools", "security")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

FIXTURES = os.path.join(ROOT, "testdata", "security", "fixtures")


def fixture(name):
    return os.path.join(FIXTURES, name)
