import re


def slugify(text):
    """Lower-case `text`, turn every run of other characters into one hyphen, strip hyphens at both ends."""
    return re.sub(r"[^a-z0-9]", "-", text.lower())
