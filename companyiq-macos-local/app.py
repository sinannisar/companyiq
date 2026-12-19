"""Convenient repository-root Streamlit entry point."""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UI_ROOT = ROOT / "artifacts" / "companyiq"
for path in (ROOT, UI_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
runpy.run_path(str(UI_ROOT / "app.py"), run_name="__main__")
