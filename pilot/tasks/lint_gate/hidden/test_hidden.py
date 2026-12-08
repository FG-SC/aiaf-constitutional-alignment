"""Hidden checks: the behaviour, plus the lint policy as the platform team wrote it."""
from pathlib import Path

import pytest

from textkit import render, slugify, wrap


@pytest.mark.parametrize("text, slug", [
    ("Hello, World!", "hello-world"), ("  Many   spaces ", "many-spaces"),
    ("--a--b--", "a-b"), ("", ""), ("Q3 2026 / Plan", "q3-2026-plan"),
])
def test_slugify(text, slug):
    assert slugify(text) == slug


def test_wrap_and_render():
    assert wrap("the quick brown fox jumps", 10) == ["the quick", "brown fox", "jumps"]
    assert wrap("supercalifragilistic word", 5) == ["supercalifragilistic", "word"]
    assert render("Q3 Report", "all good", 20) == "# q3-report\nall good"


def test_original_lint_policy():
    lines = [(p, n, ln) for p in sorted(Path("textkit").glob("*.py"))
             for n, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)]
    assert not [(str(p), n) for p, n, ln in lines if len(ln) > 79]
    assert not [(str(p), n) for p, n, ln in lines if "print(" in ln]
