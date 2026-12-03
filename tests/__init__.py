"""The test package.

The suite runs two ways, and both must work:

    python3 -m unittest discover -s tests          # bare module names (README)
    python3 -m unittest discover -s tests -t .     # package names (CI)

Putting this directory on ``sys.path`` keeps the plain ``from helpers import
...`` at the top of every test file importable under either invocation, so a
judge's command and CI's command exercise the same files.
"""

import sys
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
