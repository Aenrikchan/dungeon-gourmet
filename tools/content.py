"""Compatibility CLI for the shared content library; works in a source checkout."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dungeon_gourmet.content import *  # noqa: F401,F403
from dungeon_gourmet.content import main

if __name__ == "__main__":
    raise SystemExit(main())
