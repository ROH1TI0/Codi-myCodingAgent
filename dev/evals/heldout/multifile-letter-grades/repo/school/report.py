from .scale import letter


def report(scores):
    """Lines like 'Ana: 91 (A)', sorted by name."""
    return [f"{name}: {score} ({letter(score)})" for name, score in sorted(scores.items())]
