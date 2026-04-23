from __future__ import annotations

import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent

for path in (str(BACKEND_DIR), str(REPO_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)
