"""
ZenithX ERP — Application Entry Point

Usage:
    python main.py
"""

from __future__ import annotations

import sys
from pathlib import Path
import uvicorn


def main() -> int:
    """Application entry point: launches the FastAPI backend server."""
    project_root = Path(__file__).resolve().parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

    print("[BOOT] Starting ZenithX ERP FastAPI server on http://127.0.0.1:8000 ...")
    uvicorn.run("app.api.main:app", host="127.0.0.1", port=8000, reload=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
