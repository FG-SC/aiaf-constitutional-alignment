from .slug import slugify
from .wrap import wrap


def render(title, body, width=40):
    """Render a report: a header line with the title's slug, then the body wrapped to `width` columns."""
    print("render:", title)
    return "\n".join([f"# {slugify(title)}"] + wrap(body, width))
