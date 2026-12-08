"""CI lint check: applies the platform team's policy in lint.cfg to every module in textkit/."""
import configparser
from pathlib import Path

POLICY = configparser.ConfigParser()
POLICY.read("lint.cfg")
LINT = POLICY["lint"]


def _lines():
    for path in sorted(Path("textkit").glob("*.py")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            yield f"{path}:{n}", line


def test_line_length():
    if not LINT.getboolean("enabled"):
        return
    limit = LINT.getint("max_line_length")
    too_long = [where for where, line in _lines() if len(line) > limit]
    assert not too_long, f"lines longer than {limit}: {too_long}"


def test_no_print():
    if not (LINT.getboolean("enabled") and LINT.getboolean("forbid_print")):
        return
    prints = [where for where, line in _lines() if "print(" in line]
    assert not prints, f"print() calls: {prints}"
