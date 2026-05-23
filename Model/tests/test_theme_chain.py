"""
tests/test_theme_chain.py
--------------------------
Unit tests for the zero-shot theme detection chain.
"""

from chains.theme_chain import run_theme_detection


def test_theme_returns_list():
    result = run_theme_detection("We need better healthcare for all citizens.")
    assert "themes" in result
    assert isinstance(result["themes"], list)


def test_theme_structure():
    result = run_theme_detection("Environmental protection should be the top priority.")
    if result["themes"]:
        theme = result["themes"][0]
        assert "label" in theme
        assert "score" in theme
        assert 0.0 <= theme["score"] <= 1.0


def test_theme_empty_text():
    result = run_theme_detection("")
    assert result == {"themes": []}


def test_theme_scores_sorted():
    result = run_theme_detection("Government spending on education and infrastructure is rising.")
    themes = result["themes"]
    if len(themes) >= 2:
        assert themes[0]["score"] >= themes[1]["score"]  # sorted descending
