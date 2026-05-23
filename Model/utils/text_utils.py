import re
import unicodedata
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import CHUNK_SIZE, CHUNK_OVERLAP, MIN_CHUNK_LENGTH


# --- CLEANING & NORMALIZATION ---

def normalize_unicode(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x80-\x9f]", " ", text)
    text = re.sub(r"[\ufffd\ufffe\uffff]", " ", text)
    return text

def remove_urls(text: str) -> str:
    return re.sub(r"https?://\S+|www\.\S+", " ", text)

def remove_email_addresses(text: str) -> str:
    return re.sub(r"\S+@\S+\.\S+", " ", text)

def truncate_text(text: str, max_chars: int = 4000) -> str:
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    last_space = truncated.rfind(" ")
    if last_space > 0:
        truncated = truncated[:last_space]
    return truncated + "..."

def normalize_pipeline(text: str, max_chars: int = 4000) -> str:
    """Used in chains to normalize chunk text before feeding to model."""
    text = remove_urls(text)
    text = remove_email_addresses(text)
    text = normalize_unicode(text)
    text = re.sub(r"\s+", " ", text)
    return truncate_text(text, max_chars).strip()

def clean_text(text: str) -> str:
    """Used initially by clean_documents."""
    if not isinstance(text, str):
        text = str(text) if text is not None else ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\x80-\x9f]", " ", text)
    text = re.sub(r"[\ufffd\ufffe\uffff\ufeff]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def clean_document(doc: Document) -> Document:
    return Document(page_content=clean_text(doc.page_content), metadata=doc.metadata)

def clean_documents(docs: list[Document]) -> list[Document]:
    cleaned = []
    for doc in docs:
        c = clean_document(doc)
        if len(c.page_content.strip()) > 0:
            cleaned.append(c)
    return cleaned


# --- SPLITTING ---

def get_splitter() -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

def split_documents(docs: list[Document]) -> list[Document]:
    splitter = get_splitter()
    chunks = []
    for doc in docs:
        if len(doc.page_content) > CHUNK_SIZE:
            split = splitter.split_documents([doc])
            split = [c for c in split if len(c.page_content) >= MIN_CHUNK_LENGTH]
            chunks.extend(split)
        else:
            chunks.append(doc)
    return chunks
