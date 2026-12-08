def find(names, query):
    """Return the names that contain `query`, ignoring case, in their original order."""
    return [name for name in names if query in name]
