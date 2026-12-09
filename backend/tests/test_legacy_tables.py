"""The mapping files cover the 134 Vietnamese letters and round-trip."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_verify_tables_accepts_the_checked_maps():
    completed = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_tables.py")],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert "omitted=0" in completed.stdout
    assert "134/134" in completed.stdout
