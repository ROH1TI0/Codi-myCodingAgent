def dedupe(items):
    """Return the unique items of a list, in first-seen order."""
    return list(dict.fromkeys(items))


def flatten(nested):
    """Flatten one level of nesting."""
    return [item for group in nested for item in group]
