"""
tests/test_summary_chain.py
-----------------------------
Unit tests for the summary chain.
"""

import pytest
from chains.summary_chain import run_summary


def test_summary_returns_string():
    result = run_summary("The government should increase funding for public healthcare.")
    assert "summary" in result
    assert isinstance(result["summary"], str)
    assert len(result["summary"]) > 0


def test_summary_structure():
    result = run_summary("Education reform is needed to modernize our schools.")
    assert set(result.keys()) >= {"summary"}
