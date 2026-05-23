"""
config.py
---------
Central configuration for the AI-powered sentiment analyzer pipeline.
All model IDs, API tokens, theme labels, and chunking settings live here.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── HuggingFace API ────────────────────────────────────────────────────────────
HUGGINGFACEHUB_API_TOKEN: str = os.getenv("HUGGINGFACEHUB_API_TOKEN", "")

# ── Model IDs ─────────────────────────────────────────────────────────────────
# Sentiment: 3-class (positive / neutral / negative), great for feedback text
SENTIMENT_MODEL_ID: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"

# Theme detection: zero-shot classification — no training needed
THEME_MODEL_ID: str = "facebook/bart-large-mnli"

# Summarization: dedicated summarizer — free HF Inference API, no provider credits needed
SUMMARY_MODEL_ID: str = "facebook/bart-large-cnn"
SUMMARY_PROVIDER: str = "auto"  # kept for reference, not used by InferenceClient.summarization()

# Keywords: local KeyBERT model — no API call, no quota used
KEYWORD_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

# ── Theme Labels ───────────────────────────────────────────────────────────────
# Edit these to match your project's legislative domain
THEME_LABELS: list[str] = [
    "Healthcare",
    "Environment",
    "Economy",
    "Infrastructure",
    "Education",
    "Privacy",
    "Defense",
    "Other",
]

# ── Text Splitter Settings ─────────────────────────────────────────────────────
CHUNK_SIZE: int = 1000        # characters per chunk
CHUNK_OVERLAP: int = 100      # overlap between chunks to preserve context
MIN_CHUNK_LENGTH: int = 50    # skip chunks shorter than this

# ── Keyword Extraction Settings ────────────────────────────────────────────────
TOP_N_KEYWORDS: int = 10      # number of keywords to extract per document

# ── Summary Settings ───────────────────────────────────────────────────────────
SUMMARY_MAX_NEW_TOKENS: int = 256
SUMMARY_TEMPERATURE: float = 0.3   # low temp = more factual, less creative
