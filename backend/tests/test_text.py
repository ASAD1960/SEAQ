from app.processing.text import light_stem, normalize_text, tokenize


def test_normalize_collapses_whitespace_and_case():
    assert normalize_text("  Hello\n\tWORLD  ") == "hello world"


def test_tokenize_removes_stopwords_and_punctuation():
    assert tokenize("The cost of Energy, is falling!", stem=False) == ["cost", "energy", "falling"]


def test_stemming_is_consistent():
    assert light_stem("costs") == "cost" and light_stem("policies") == "policy" and light_stem("class") == "class"
    assert tokenize("Costs") == tokenize("cost")


def test_empty_input():
    assert tokenize("") == [] and tokenize(None) == []
