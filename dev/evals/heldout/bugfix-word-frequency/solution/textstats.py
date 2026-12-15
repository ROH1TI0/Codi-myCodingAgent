import string
from collections import Counter


def word_counts(text):
    """Count how often each word appears, ignoring case and surrounding punctuation."""
    words = (word.strip(string.punctuation).lower() for word in text.split())
    return dict(Counter(word for word in words if word))


def top_words(text, n=3):
    """The n most common words, most common first."""
    counts = word_counts(text)
    return sorted(counts, key=lambda word: (-counts[word], word))[:n]
