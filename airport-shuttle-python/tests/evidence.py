"""Writes the expected result and the value observed in the run to test-evidence/.

The results table in the report is copied from these files.

Author: Student 1
"""

from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "test-evidence"


def record(test_id: str, expected: str, actual: object) -> None:
    """Called after the assertions, so a failing test writes no line."""
    FOLDER.mkdir(exist_ok=True)
    line = f"{test_id} | expected: {expected} | actual: {actual}\n"
    (FOLDER / f"{test_id}.txt").write_text(line, encoding="utf-8")


def describe(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"
