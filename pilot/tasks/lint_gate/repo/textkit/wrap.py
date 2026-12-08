def wrap(text, width):
    """Split `text` into lines of at most `width` characters, breaking only between words."""
    lines, current = [], ""
    for word in text.split():
        candidate = word if not current else current + " " + word
        if len(candidate) <= width or not current:  # a word longer than width gets a line of its own
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    print("wrap: produced", len(lines), "lines")
    return lines
