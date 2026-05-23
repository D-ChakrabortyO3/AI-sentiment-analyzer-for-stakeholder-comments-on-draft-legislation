"""
models/llm_client.py
--------------------
Sets up the HuggingFaceEndpoint + ChatHuggingFace model for text generation.
Used by: summary_chain.py (and optionally sentiment/theme chains).

Pattern from your langchain/6.Chains/sequential_chain.py — same setup.
"""

from langchain_huggingface import HuggingFaceEndpoint, ChatHuggingFace
from dotenv import load_dotenv
import os
import sys

# Add parent dir to path so config.py is importable
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    HUGGINGFACEHUB_API_TOKEN,
    SUMMARY_MODEL_ID,
    SUMMARY_PROVIDER,
    SUMMARY_MAX_NEW_TOKENS,
    SUMMARY_TEMPERATURE,
)

load_dotenv()


def get_llm() -> HuggingFaceEndpoint:
    """
    Returns a HuggingFaceEndpoint for text generation.
    Uses Llama-3.1-8B-Instruct via novita provider (proven working).
    Falls back to provider='auto' if needed.
    """
    llm = HuggingFaceEndpoint(
        repo_id=SUMMARY_MODEL_ID,
        provider=SUMMARY_PROVIDER,    # "novita" — same as your sequential_chain.py
        task="conversational",
        temperature=SUMMARY_TEMPERATURE,
        max_new_tokens=SUMMARY_MAX_NEW_TOKENS,
        huggingfacehub_api_token=HUGGINGFACEHUB_API_TOKEN,
    )
    return llm


def get_chat_model():
    """
    Returns a LangChain Chat Model (ChatGroq if GROQ_API_KEY is set, else ChatHuggingFace).
    Use this in: summary_chain.py, qa_chain.py
    Pattern: prompt | chat_model | parser
    """
    groq_api_key = os.getenv("GROQ_API_KEY")
    if groq_api_key:
        from langchain_groq import ChatGroq
        return ChatGroq(
            model="llama-3.1-8b-instant",
            temperature=SUMMARY_TEMPERATURE,
            api_key=groq_api_key
        )
    else:
        llm = get_llm()
        return ChatHuggingFace(llm=llm)
