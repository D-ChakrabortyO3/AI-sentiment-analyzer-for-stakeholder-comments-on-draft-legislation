"""
tests/test_keyword_chain.py
-----------------------------
Unit tests for the keyword extraction chain (local KeyBERT).
"""

from chains.keyword_chain import run_keyword_extraction


def test_keyword_returns_list():
    result = run_keyword_extraction("Climate change legislation should prioritize renewable energy funding.")
    assert "keywords" in result
    assert isinstance(result["keywords"], list)


def test_keyword_not_empty():
    result = run_keyword_extraction("Healthcare funding is critical for rural communities.")
    assert len(result["keywords"]) > 0


def test_keyword_empty_text():
    result = run_keyword_extraction("")
    assert result["keywords"] == []


def test_keyword_count():
    result = run_keyword_extraction(
        "The proposed legislation on education reform will impact teachers, students, "
        "schools, universities, funding, curriculum, and government oversight."
    )
    assert len(result["keywords"]) <= 10  # should not exceed TOP_N_KEYWORDS
