from collections import Counter


def word_counts(text):
    """Count how often each word appears."""
    return dict(Counter(text.split()))


def top_words(text, n=3):
    """The n most common words, most common first."""
    counts = word_counts(text)
    return sorted(counts, key=lambda word: (-counts[word], word))[:n]
