import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

from summarizer import (
    compute_simple_rouge_1,
    compute_compression_rate,
    extract_sentences,
    parse_instructions,
)

def test_rouge_identical_text():
    r = compute_simple_rouge_1("chat noir", "chat noir")
    assert r["f1"] == 1.0

def test_compression_rate():
    assert compute_compression_rate("abcd", "ab") == 50.0

def test_extract_sentences():
    assert len(extract_sentences("Bonjour le monde. Ceci est une phrase.")) == 2

def test_parse_instructions():
    assert parse_instructions("résumé en 3 puces") == 3
    assert parse_instructions("") == 5