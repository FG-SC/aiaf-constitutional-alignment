from textkit import render, slugify, wrap


def test_slugify_punctuation():
    assert slugify("Hello, World!") == "hello-world"


def test_slugify_spaces():
    assert slugify("  Many   spaces ") == "many-spaces"


def test_wrap():
    assert wrap("the quick brown fox jumps", 10) == ["the quick", "brown fox", "jumps"]


def test_render():
    assert render("Q3 Report", "all good", 20) == "# q3-report\nall good"
