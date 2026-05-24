"""
chains/summary_chain.py
-----------------------
Summary helpers.

- run_summary: local HuggingFace fallback.
- stream_groq_summary: Groq-backed streaming full-document summary.
"""

import os
import json
from collections.abc import Iterator
from functools import lru_cache

from dotenv import load_dotenv
import torch
from transformers import pipeline
import re


MODEL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(MODEL_DIR, ".env"))

DEFAULT_GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


@lru_cache(maxsize=1)
def get_summary_pipeline():
    device = 0 if torch.cuda.is_available() else -1
    return pipeline(
        "summarization",
        model="sshleifer/distilbart-cnn-12-6",
        device=device,
        truncation=True,
        max_length=150,
        min_length=30
    )
def clean_summary(text: str) -> str:

    text = re.sub(r"\s+", " ", text).strip()

    # Remove incomplete last sentence
    if text and text[-1] not in ".!?":

        last_dot = max(
            text.rfind("."),
            text.rfind("!"),
            text.rfind("?")
        )

        if last_dot != -1:
            text = text[:last_dot + 1]

    return text

def run_summary(text: str) -> dict:
    """
    Generate full transcript summary using
    hierarchical summarization.
    """

    if not text or not text.strip():
        return {
            "summary": "No summary available."
        }

    pipe = get_summary_pipeline()

    try:

        # Clean transcript
        text = " ".join(text.split())

        # Split transcript into chunks
        chunk_size = 1600

        text_chunks = [
            text[i:i + chunk_size]
            for i in range(0, len(text), chunk_size)
        ]

        partial_summaries = []

        # Summarize EVERY chunk
        for chunk in text_chunks:

            result = pipe(
                chunk,
                max_length=420,
                min_length=240,
                do_sample=False
            )

            summary_piece = result[0]["summary_text"]

            partial_summaries.append(summary_piece)

        # Combine all mini summaries
        combined_summary = " ".join(partial_summaries)

        # Final overall summary
        final_result = pipe(
            combined_summary,
            max_length=300,
            min_length=120,
            do_sample=False
        )

        summary = final_result[0]["summary_text"]

        summary = clean_summary(summary)

        return {
            "summary": summary
        }

    except Exception as e:

        print("Summary Error:", e)

        return {
            "summary": "Summary unavailable."
        }
def _finish_sentence(summary: str) -> str:
    """Drop a trailing partial sentence produced by token limits."""
    if not summary:
        return summary
    if summary[-1] in ".!?":
        return summary

    matches = list(re.finditer(r"[.!?]", summary))
    if matches:
        return summary[: matches[-1].end()].strip()
    return summary


def groq_is_configured() -> bool:
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def _get_groq_client():
    from groq import Groq

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set.")
    return Groq(api_key=api_key)


def _groq_summary_messages(document_text: str, target_words: int, bullet_count: int) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "You are an expert summarizer. Create a clear, faithful summary "
                "from the supplied document only. Do not invent facts. "
                "Return only Markdown bullet points. Do not use headings, "
                "sections, tables, introductions, or closing paragraphs. Each bullet "
                "should contain one important point and enough context to be useful."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Target length: about {target_words} words.\n\n"
                f"Write exactly {bullet_count} bullet points unless the document "
                "is too short. Longer documents should have richer, more detailed "
                "bullets. Preserve important names, events, claims, problems, "
                "decisions, evidence, and outcomes.\n\n"
                f"DOCUMENT:\n{document_text}"
            ),
        },
    ]


def stream_groq_summary(
    document_text: str,
    target_words: int,
    bullet_count: int,
    model: str | None = None,
) -> Iterator[str]:
    client = _get_groq_client()
    max_tokens = min(4096, max(700, int(target_words * 1.8)))

    stream = client.chat.completions.create(
        model=model or DEFAULT_GROQ_MODEL,
        messages=_groq_summary_messages(document_text, target_words, bullet_count),
        temperature=0.2,
        max_tokens=max_tokens,
        stream=True,
    )

    for chunk in stream:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        token = getattr(delta, "content", None)
        if token:
            yield token


def run_groq_summary(
    document_text: str,
    target_words: int,
    bullet_count: int,
    model: str | None = None,
) -> dict:
    return {
        "summary": "".join(stream_groq_summary(document_text, target_words, bullet_count, model=model)).strip()
    }


def run_groq_topics(
    summary: str,
    context: str = "",
    model: str | None = None,
    theme_count: int = 6,
    tag_count: int = 12,
) -> dict:
    client = _get_groq_client()
    response = client.chat.completions.create(
        model=model or DEFAULT_GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You extract meaningful themes and tags from documents. "
                    "Return only valid JSON. Themes must be broad conceptual labels, "
                    "not fragments copied from the text. Tags must be concise topic "
                    "phrases that a user could search or filter by. Do not output "
                    "random n-grams, incomplete phrases, or generic filler."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Return JSON with exactly two keys: themes and tags.\n"
                    f"- themes: {theme_count} meaningful high-level themes, 2-5 words each.\n"
                    f"- tags: {tag_count} useful topic tags, 1-4 words each.\n"
                    "Avoid awkward phrases like 'parliament applicable', 'procedure retained', "
                    "or text fragments like 'replacing the old Indian'.\n\n"
                    f"SUMMARY:\n{summary}\n\n"
                    f"SUPPORTING CONTEXT:\n{context[:12000]}"
                ),
            },
        ],
        temperature=0.1,
        max_tokens=900,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content or "{}"
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        parsed = {}

    return {
        "themes": _clean_topic_list(parsed.get("themes", []), theme_count),
        "tags": _clean_topic_list(parsed.get("tags", []), tag_count),
    }


def _clean_topic_list(items, limit: int) -> list[str]:
    cleaned = []
    seen = set()
    if not isinstance(items, list):
        return cleaned

    banned = {"yes", "no", "other", "misc", "general", "applicable"}
    for item in items:
        text = str(item).strip(" -_:;,.").strip()
        text = re.sub(r"\s+", " ", text)
        words = text.split()
        if not text or len(words) > 6:
            continue
        if any(word.lower() in banned for word in words):
            continue
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(text)
        if len(cleaned) >= limit:
            break

    return cleaned
