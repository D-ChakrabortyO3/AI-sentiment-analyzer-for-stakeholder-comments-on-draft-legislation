"""
models/embeddings_client.py
---------------------------
Sets up the local sentence-transformers model for KeyBERT keyword extraction.
No API call needed — runs fully locally. Zero quota usage.
"""

from keybert import KeyBERT
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
import os
import sys
from functools import lru_cache

# Always load .env from the Model/ directory (parent of this file's models/ dir)
_env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
load_dotenv(dotenv_path=_env_path)

# Set HF_TOKEN from the same env var so sentence-transformers stops warning
hf_token = os.getenv("HUGGINGFACEHUB_API_TOKEN", "")
if hf_token:
    os.environ["HF_TOKEN"] = hf_token

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import KEYWORD_EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_keyword_model() -> KeyBERT:
    """
    Returns a KeyBERT instance backed by all-MiniLM-L6-v2.
    Lazy-loaded and cached without depending on any UI framework.
    """
    sentence_model = SentenceTransformer(KEYWORD_EMBEDDING_MODEL)
    return KeyBERT(model=sentence_model)
