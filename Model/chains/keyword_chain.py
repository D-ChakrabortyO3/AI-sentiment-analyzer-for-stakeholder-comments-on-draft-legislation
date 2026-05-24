"""
chains/keyword_chain.py
------------------------
Keyword extraction using KeyBERT (local — no API call needed).
Returns: { "keywords": [str, ...] }

KeyBERT uses sentence-transformers/all-MiniLM-L6-v2 under the hood.
No LLM prompt needed — pure embedding-based extraction.
"""

from models.embeddings_client import get_keyword_model
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import TOP_N_KEYWORDS

KEYWORD_PARAMS = {
    "keyphrase_ngram_range": (1, 2),
    "stop_words": "english",
    "use_mmr": True,
    "diversity": 0.5,
}
def run_keyword_extraction(text: str) -> dict:
    """
    Extract top keywords from a text string using KeyBERT.

    Args:
        text: The cleaned comment text.

    Returns:
        dict with key: keywords (list of strings)
    """

    if not text.strip():
        return {"keywords": []}

    kw_model = get_keyword_model()

    # KeyBERT returns list of (keyword, score) tuples
    keyword_tuples = kw_model.extract_keywords(
        text,
        top_n=TOP_N_KEYWORDS,
        **KEYWORD_PARAMS,
    )

    # Return only keyword strings
    keywords = [kw for kw, _score in keyword_tuples]

    clean_keywords = []

    for kw in keywords:

        word = kw.strip().title()

        # Remove very short words
        if len(word) < 4:
            continue

        # Remove keywords containing numbers
        if any(char.isdigit() for char in word):
            continue

        clean_keywords.append(word)

    # Remove duplicates
    clean_keywords = list(dict.fromkeys(clean_keywords))

    return {
        "keywords": clean_keywords[:6]
    }

