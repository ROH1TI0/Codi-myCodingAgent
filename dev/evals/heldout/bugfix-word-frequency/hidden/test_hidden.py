from textstats import top_words, word_counts


def test_case_and_punctuation_ignored():
    assert word_counts("Hello, hello! HELLO world.") == {"hello": 3, "world": 1}


def test_inner_apostrophes_kept_and_lone_punctuation_dropped():
    assert word_counts("Don't stop -- don't!") == {"don't": 2, "stop": 1}


def test_top_words_uses_normalized_counts():
    assert top_words("b B b. a A c", 2) == ["b", "a"]
