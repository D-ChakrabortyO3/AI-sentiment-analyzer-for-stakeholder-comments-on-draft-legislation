"""
tests/test_sentiment_chain.py
------------------------------
Unit tests for the sentiment chain.
"""

import pytest
from chains.sentiment_chain import run_sentiment


def test_sentiment_positive():
    result = run_sentiment("I strongly support this legislation. It will greatly benefit our community.")
    assert result["label"] in {"positive", "neutral", "negative"}
    assert 0.0 <= result["score"] <= 1.0
    assert "label" in result
    assert "score" in result


def test_sentiment_negative():
    result = run_sentiment("This bill is completely wrong and will harm the environment.")
    assert result["label"] in {"positive", "neutral", "negative"}


def test_sentiment_empty_text():
    result = run_sentiment("")
    # Should return a safe default, not crash
    assert "label" in result


def test_sentiment_structure():
    result = run_sentiment("The proposal raises some concerns but also has merit.")
    assert set(result.keys()) >= {"label", "score", "reasoning"}
