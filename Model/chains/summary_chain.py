"""
chains/summary_chain.py
-----------------------
Summary helpers.

- run_summary: Groq-backed summary with a local extractive fallback.
- stream_groq_summary: Groq-backed streaming full-document summary.
"""

import os
import json
from collections.abc import Iterator
from collections import Counter

from dotenv import load_dotenv
import re


MODEL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(MODEL_DIR, ".env"), override=True)

DEFAULT_GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_SUMMARY_MAX_CHARS = int(os.getenv("GROQ_SUMMARY_MAX_CHARS", "12000"))

FALLBACK_STOP_WORDS = {
    "about", "after", "also", "among", "because", "before", "being",
    "between", "could", "during", "from", "have", "into", "more",
    "only", "other", "over", "should", "such", "than", "that",
    "their", "there", "these", "this", "those", "through", "under",
    "were", "when", "where", "which", "while", "with", "would",
    "your", "youre", "theyre", "ill", "ive", "cant", "dont",
    "just", "like", "look", "yeah", "okay", "right", "really",
}

LOW_VALUE_TRANSCRIPT_PHRASES = (
    "by the way",
    "subscribe",
    "like the video",
    "smash the",
    "down below",
    "i can't lie",
    "i cant lie",
    "i mean",
    "i can't believe",
    "i cant believe",
    "look at",
    "for sure",
    "right now",
    "what has he done",
    "where's our",
    "wheres our",
    "oh and",
    "bro",
)


def clean_summary(text: str) -> str:

    lines = []
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            lines.append(line)

    text = "\n".join(lines).strip()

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


def _normalize_document_text(text: str) -> str:
    normalized_text = re.sub(r"\\n", "\n", text)
    normalized_text = re.sub(r"\r\n?", "\n", normalized_text).strip()
    split_ready_text = re.sub(r"\n+", ". ", normalized_text)
    return re.sub(r"\s+", " ", split_ready_text).strip()


def is_rate_limit_error(error: Exception) -> bool:
    message = str(error).lower()
    return "429" in message or "rate_limit" in message or "rate limit" in message


def compact_document_for_summary(text: str, max_chars: int = GROQ_SUMMARY_MAX_CHARS) -> str:
    text = _normalize_document_text(text)
    if len(text) <= max_chars:
        return text

    head_chars = max_chars // 2
    tail_chars = max_chars - head_chars
    return (
        text[:head_chars].rstrip()
        + "\n\n[...middle content omitted to stay within API token limits...]\n\n"
        + text[-tail_chars:].lstrip()
    )


def _split_candidate_sentences(text: str) -> list[str]:
    clean_text = _normalize_document_text(text)
    return [
        sentence.strip(" -")
        for sentence in re.split(r"(?<=[.!?])\s+|;\s+", clean_text)
        if len(sentence.split()) >= 6
    ]


def _sentence_key(sentence: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", sentence.lower()).strip()


def _is_low_value_sentence(sentence: str) -> bool:
    lower = sentence.lower()
    if any(phrase in lower for phrase in LOW_VALUE_TRANSCRIPT_PHRASES):
        return True
    if len(re.findall(r"[A-Za-z]{3,}", sentence)) < 5:
        return True
    if sentence.count("?") > 1 or sentence.count("!") > 1:
        return True
    return False


def _too_similar(first: str, second: str) -> bool:
    first_words = set(_sentence_key(first).split())
    second_words = set(_sentence_key(second).split())
    if not first_words or not second_words:
        return False
    overlap = len(first_words & second_words) / max(len(first_words | second_words), 1)
    return overlap >= 0.78


def _fallback_words(text: str) -> list[str]:
    return [
        word.lower()
        for word in re.findall(r"[A-Za-z][A-Za-z'-]{2,}", text)
        if word.lower().replace("'", "") not in FALLBACK_STOP_WORDS
    ]


def _extract_top_entities(text: str, limit: int = 5) -> list[str]:
    candidates = re.findall(
        r"\b[A-Z][A-Za-z0-9']+(?:\s+[A-Z][A-Za-z0-9']+){0,3}\b",
        text,
    )
    counts = Counter()
    banned = {
        "And", "But", "The", "This", "That", "So", "Now", "Okay", "Meanwhile",
        "By", "Oh", "A",
    }
    for candidate in candidates:
        candidate = candidate.strip()
        if candidate in banned or len(candidate) < 4:
            continue
        counts[candidate] += 1

    entities = []
    seen = set()
    for entity, _count in counts.most_common(limit * 2):
        key = entity.lower()
        if key in seen:
            continue
        seen.add(key)
        entities.append(entity)
        if len(entities) >= limit:
            break
    return entities


def _extract_top_terms(text: str, limit: int = 5) -> list[str]:
    counts = Counter(_fallback_words(text))
    terms = []
    for word, _count in counts.most_common(limit * 3):
        if len(word) < 4:
            continue
        terms.append(word)
        if len(terms) >= limit:
            break
    return terms


def _clean_fallback_sentence(sentence: str, max_sentence_words: int) -> str:
    sentence = re.sub(r"\s+", " ", sentence).strip(" -")
    sentence = re.sub(r"^(and|but|so|oh|okay|now),?\s+", "", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"^(now|meanwhile|even),?\s+", "", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"^I hired\b", "The speaker hired", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\bwe['’]?ve got\b", "the club has", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\bwe['’]?re\b", "the club is", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\bwe['’]?ve\b", "the club has", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\bwe did secure\b", "the team secured", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\bwe signed\b", "the club signed", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\bwe\b", "the club", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\bour\b", "the club's", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\bkind of\b", "", sentence, flags=re.IGNORECASE)
    sentence = re.sub(r"\s+", " ", sentence).strip()
    if sentence and sentence[0].islower():
        sentence = sentence[0].upper() + sentence[1:]
    words = sentence.split()
    if len(words) > max_sentence_words:
        sentence = " ".join(words[:max_sentence_words]).rstrip(" ,;:") + "."
    elif sentence and sentence[-1] not in ".!?":
        sentence = sentence.rstrip(" ,;:") + "."
    return sentence


def _matches_category(sentence: str, pattern: str) -> bool:
    return re.search(pattern, sentence, re.IGNORECASE) is not None


def run_local_extractive_summary(
    text: str,
    bullet_count: int | None = None,
    max_sentence_words: int = 38,
) -> str:
    """
    Lightweight fallback summary that works without an API call.

    It filters transcript filler, ranks useful sentences by keyword frequency,
    deduplicates near-repeated lines, and returns Markdown bullets so the
    frontend still has readable content when Groq is unavailable.
    """

    clean_text = _normalize_document_text(text)
    sentences = _split_candidate_sentences(text)

    if not sentences:
        return clean_text[:900].strip() or "No summary available."

    bullet_count = bullet_count or min(6, max(4, len(sentences) // 5))
    words = _fallback_words(clean_text)
    frequencies = Counter(words)

    scored = []
    for index, sentence in enumerate(sentences):
        if _is_low_value_sentence(sentence):
            continue

        sentence_words = _fallback_words(sentence)
        if not sentence_words:
            continue

        score = sum(frequencies.get(word, 0) for word in sentence_words) / max(len(sentence_words), 1)
        if re.search(r"\b(manager|budget|signed|sold|transfer|midfielder|players?|team|club|league|performance|protest|system|tactical|support|concern|implementation|policy|decision)\b", sentence, re.IGNORECASE):
            score += 1.5
        if re.search(r"\b[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)+\b", sentence):
            score += 0.7
        score += max(0, 0.5 - (index / max(len(sentences), 1)))
        scored.append((score, index, sentence))

    selected = []
    selected_indexes = set()
    category_patterns = [
        r"\b(manager|coach|tactical|system|squad)\b",
        r"\b(sign|signed|signing|sold|offer|deal|budget|transfer)\b",
        r"\b(league|match|game|win|loss|draw|performance|competition|table)\b",
        r"\b(protest|concern|problem|demanding|unhappy|struggl|fallen|risk|issue)\b",
    ]
    ranked = sorted(scored, reverse=True)

    for pattern in category_patterns:
        for _score, index, sentence in ranked:
            if index in selected_indexes or not _matches_category(sentence, pattern):
                continue
            cleaned = _clean_fallback_sentence(sentence, max_sentence_words)
            if not cleaned or any(_too_similar(cleaned, existing) for existing in selected):
                continue
            selected.append(cleaned)
            selected_indexes.add(index)
            break

    for _score, index, sentence in ranked:
        if index in selected_indexes:
            continue
        cleaned = _clean_fallback_sentence(sentence, max_sentence_words)
        if not cleaned:
            continue
        if any(_too_similar(cleaned, existing) for existing in selected):
            continue
        selected.append(cleaned)
        selected_indexes.add(index)
        if len(selected) >= max(1, bullet_count - 1):
            break

    selected.sort(key=lambda sentence: clean_text.find(sentence[:40]))

    bullets = []
    entities = _extract_top_entities(clean_text)
    terms = _extract_top_terms(clean_text)
    if entities or terms:
        focus_parts = []
        if entities:
            focus_parts.append(", ".join(entities[:4]))
        if terms:
            focus_parts.append("recurring themes such as " + ", ".join(terms[:4]))
        bullets.append(f"- The document focuses on {' and '.join(focus_parts)}.")

    for sentence in selected[:bullet_count - len(bullets)]:
        bullets.append(f"- {sentence}")

    return "\n".join(bullets) if bullets else "No summary available."

def run_summary(
    text: str,
    target_words: int | None = None,
    bullet_count: int | None = None,
    model: str | None = None,
    **_ignored,
) -> dict:
    """
    Generate a summary with Groq.

    Set GROQ_API_KEY in Model/.env for model-generated summaries.
    """

    if not text or not text.strip():
        return {
            "summary": "No summary available."
        }

    try:
        text = compact_document_for_summary(text)
        word_count = len(text.split())
        target_words = target_words or min(280, max(90, word_count // 8))
        bullet_count = bullet_count or min(5, max(3, target_words // 80))
        summary = run_groq_summary(
            text,
            target_words=target_words,
            bullet_count=bullet_count,
            model=model,
        )["summary"]

        return {
            "summary": clean_summary(summary) if summary else "Summary unavailable."
        }

    except RuntimeError as e:
        print("Groq Summary Runtime Error:", e)
        return {
            "summary": f"Summary unavailable: {e}"
        }

    except Exception as e:
        print("Groq Summary Error:", e)
        return {
            "summary": "Summary unavailable due to API error."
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
    max_tokens = min(1200, max(350, int(target_words * 1.5)))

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
    client = _get_groq_client()
    max_tokens = min(1200, max(350, int(target_words * 1.5)))

    try:
        response = client.chat.completions.create(
            model=model or DEFAULT_GROQ_MODEL,
            messages=_groq_summary_messages(document_text, target_words, bullet_count),
            temperature=0.2,
            max_tokens=max_tokens,
            stream=False,
        )
        content = response.choices[0].message.content or ""
        return {
            "summary": content.strip()
        }

    except Exception as non_stream_error:
        print("Groq Non-stream Summary Error:", non_stream_error)
        if is_rate_limit_error(non_stream_error):
            raise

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
