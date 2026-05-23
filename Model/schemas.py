"""
schemas.py
----------
Pydantic schemas for ALL structured outputs in the pipeline.
Every chain returns one of these models — ensuring clean JSON for the backend.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ── Per-document chain outputs ─────────────────────────────────────────────────

class SentimentResult(BaseModel):
    label: str = Field(description="Sentiment label: positive, neutral, or negative")
    score: float = Field(description="Confidence score between 0.0 and 1.0")
    reasoning: Optional[str] = Field(default=None, description="Brief explanation of the sentiment")


class ThemeScore(BaseModel):
    label: str = Field(description="Theme label from predefined list")
    score: float = Field(description="Relevance score between 0.0 and 1.0")


class ThemeResult(BaseModel):
    themes: list[ThemeScore] = Field(description="Ranked list of detected themes with scores")


class KeywordResult(BaseModel):
    keywords: list[str] = Field(description="Top keywords extracted from the document")


class SummaryResult(BaseModel):
    summary: str = Field(description="Concise summary of the document's main points")


# ── Per-document combined result ───────────────────────────────────────────────

class DocumentResult(BaseModel):
    doc_id: int = Field(description="Document index in the uploaded file")
    text_preview: str = Field(description="First 200 characters of the document")
    sentiment: SentimentResult
    themes: list[ThemeScore]
    keywords: list[str]
    summary: str


# ── Aggregate stats across all documents ──────────────────────────────────────

class SentimentDistribution(BaseModel):
    positive: int = Field(default=0)
    neutral: int = Field(default=0)
    negative: int = Field(default=0)


class AggregateResult(BaseModel):
    sentiment_distribution: SentimentDistribution
    top_themes: list[str] = Field(description="Top 3 most frequent themes")
    top_keywords: list[str] = Field(description="Top 10 keywords across all documents")


# ── Final pipeline output (sent to backend) ────────────────────────────────────

class PipelineOutput(BaseModel):
    file_name: str
    processed_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    total_documents: int
    results: list[DocumentResult]
    aggregate: AggregateResult
