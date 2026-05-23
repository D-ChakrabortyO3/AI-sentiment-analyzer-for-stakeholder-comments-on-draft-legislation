import re
from collections import Counter

def run_ai_pipeline(chunks, on_progress=None) -> list[dict]:
    from chains.keyword_chain import run_keyword_extraction
    from chains.sentiment_chain import run_sentiment as classify_sentiment
    from chains.summary_chain import run_summary as summarize

    results: list[dict] = []

    for index, chunk in enumerate(chunks, start=1):
        if on_progress:
            on_progress(index, len(chunks), "start")

        text = chunk.page_content
        row = {
            "chunk": index,
            "text": text,
            "keywords": [],
            "themes": [],
            "sentiment": {},
            "summary": "",
        }

        row["sentiment"] = classify_sentiment(text)
        # Use fast local model for per-chunk summaries so Groq only needs one final call.
        row["summary"] = summarize(text, max_length=180, min_length=45).get("summary", "")
        row["keywords"] = run_keyword_extraction(text).get("keywords", [])

        results.append(row)
        
        if on_progress:
            on_progress(index, len(chunks), "end")

    return results


def build_report(results: list[dict], summary_backend: str = "local", streamed_summary: str | None = None) -> dict:
    from chains.keyword_chain import run_keyword_extraction
    from chains.summary_chain import groq_is_configured, run_groq_topics, run_summary as summarize

    sentiment_counts = Counter(
        str(row.get("sentiment", {}).get("label", "neutral")).lower()
        for row in results
    )

    keyword_counts = Counter()
    theme_scores: Counter[str] = Counter()
    summaries = []
    sentiment_timeline = []
    full_text = " ".join(row.get("text", "") for row in results)
    source_word_count = len(full_text.split())

    for row in results:
        sentiment_dict = row.get("sentiment", {})
        label = str(sentiment_dict.get("label", "neutral")).lower()
        score = float(sentiment_dict.get("score", 0.5))
        weighted_score = float(sentiment_dict.get("weighted_score", 0.0))
        sentiment_timeline.append({"label": label, "score": score, "weighted_score": weighted_score})
        
        keyword_counts.update(row.get("keywords", []))
        for theme in row.get("themes", []):
            label = str(theme.get("label", "")).strip()
            if label:
                theme_scores[label] += float(theme.get("score", 0))
        summary = str(row.get("summary", "")).strip()
        if summary and "unavailable" not in summary.lower():
            summaries.append(summary)

    document_context = build_document_context(results)
    if streamed_summary:
        document_summary = streamed_summary.strip()
    else:
        document_summary = summarize_document_context(document_context, summaries, source_word_count, summarize)
    document_tags = generate_document_tags(document_context, summaries, keyword_counts, run_keyword_extraction)
    document_themes = []
    if groq_is_configured():
        try:
            topics = run_groq_topics(
                summary=document_summary,
                context=document_context,
                theme_count=6,
                tag_count=12,
            )
            document_themes = topics.get("themes", [])
            document_tags = topics.get("tags", []) or document_tags
        except Exception:
            document_themes = []

    return {
        "sentiments": {
            "positive": sentiment_counts.get("positive", 0),
            "neutral": sentiment_counts.get("neutral", 0),
            "negative": sentiment_counts.get("negative", 0),
        },
        "keywords": document_tags or [word for word, _ in keyword_counts.most_common(12)],
        "themes": document_themes or fallback_themes_from_tags(document_tags),
        "summary": document_summary,
        "summary_markdown": format_summary_markdown(document_summary),
        "source_word_count": source_word_count,
        "summary_word_count": len(document_summary.split()),
        "summary_backend": summary_backend,
        "sentiment_timeline": sentiment_timeline,
    }


def build_document_context(results: list[dict]) -> str:
    summaries = [row.get("summary", "").strip() for row in results if row.get("summary", "").strip()]
    if summaries:
        return " ".join(summaries)

    full_text = " ".join(row.get("text", "") for row in results)
    if len(full_text) <= 6_000:
        return full_text

    head = full_text[:2_000]
    middle_start = max(0, len(full_text) // 2 - 1_000)
    middle = full_text[middle_start:middle_start + 2_000]
    tail = full_text[-2_000:]
    return " ".join([head, middle, tail])


def build_full_document_context(results: list[dict], max_chars: int = 90_000) -> str:
    full_text = "\n\n".join(row.get("text", "").strip() for row in results if row.get("text", "").strip())
    if len(full_text) <= max_chars:
        return full_text

    head = full_text[: max_chars // 2]
    tail = full_text[-max_chars // 2 :]
    return f"{head}\n\n[...middle content omitted for length...]\n\n{tail}"


def summarize_document_context(document_context: str, summaries: list[str], source_word_count: int, summarize) -> str:
    if not summaries:
        return "No summary available."

    target_words = target_summary_words(source_word_count)
    return combine_summaries(summaries, target_words)


def target_summary_words(source_word_count: int) -> int:
    if source_word_count <= 150: return max(25, int(source_word_count * 0.45))
    if source_word_count <= 500: return max(70, int(source_word_count * 0.25))
    if source_word_count <= 2_000: return max(180, int(source_word_count * 0.18))
    if source_word_count <= 8_000: return max(320, int(source_word_count * 0.10))
    return min(900, max(500, int(source_word_count * 0.07)))


def target_summary_bullets(source_word_count: int) -> int:
    if source_word_count <= 150: return 3
    if source_word_count <= 500: return 5
    if source_word_count <= 2_000: return 8
    if source_word_count <= 8_000: return 12
    if source_word_count <= 20_000: return 16
    return 20


def merge_summary_text(model_summary: str, evidence_summary: str, target_words: int) -> str:
    sentences = split_sentences(f"{model_summary} {evidence_summary}")
    selected = []
    seen = set()
    total_words = 0
    for sentence in sentences:
        key = re.sub(r"[^a-z0-9 ]", "", sentence.lower()).strip()
        if not key or key in seen:
            continue
        seen.add(key)
        selected.append(sentence)
        total_words += len(sentence.split())
        if total_words >= target_words:
            break
    return " ".join(selected) if selected else model_summary or evidence_summary


def generate_document_tags(document_context: str, summaries: list[str], keyword_counts: Counter, run_keyword_extraction) -> list[str]:
    context = document_context.strip() or " ".join(summaries)
    if context:
        tags = run_keyword_extraction(context).get("keywords", [])
        if tags:
            return normalize_labels(tags)[:12]

    return [word for word, _ in keyword_counts.most_common(12)]


def fallback_themes_from_tags(tags: list[str]) -> list[str]:
    themes = []
    for tag in tags:
        words = str(tag).split()
        if 2 <= len(words) <= 4:
            themes.append(tag.title())
        if len(themes) >= 5:
            break
    return themes


def normalize_labels(labels: list[str]) -> list[str]:
    cleaned = []
    seen = set()
    for label in labels:
        label = re.sub(r"\s+", " ", str(label).strip(" -_:;,.")).strip()
        if not label:
            continue
        key = label.lower()
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(label)
    return cleaned


def split_sentences(text: str) -> list[str]:
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
        if sentence.strip()
    ]


def format_summary_markdown(text: str) -> str:
    # Strip common LLM intro phrases the model adds despite being told not to
    _intro_patterns = [
        r"^here['\u2019]?s\s+(a\s+)?(clean\s+)?(list\s+of\s+)?(bullet\s+points?|key\s+(points?|facts?|takeaways?)|summary)[^:]*:\s*",
        r"^(here\s+are|below\s+are|the\s+following\s+(are|is))\s+[^:]*:\s*",
        r"^(key\s+(points?|takeaways?|facts?)|summary\s+of\s+[^:]+):\s*",
    ]
    stripped = text.strip()
    for pattern in _intro_patterns:
        stripped = re.sub(pattern, "", stripped, flags=re.IGNORECASE)
    text = stripped.strip()

    lines = split_sentences(text)
    formatted_lines = []
    for line in lines:
        line = line.strip()
        lower = line.lower()
        if any(bad in lower for bad in ["cnn", "ireport", "dailymail", "mail online", "http", "subscribe", "share your thoughts", "back to the page"]):
            continue
        if line:
            formatted_lines.append(f"• {line}")
    return "\n\n".join(formatted_lines)


def combine_summaries(summaries: list[str], target_words: int = 300) -> str:
    if summaries:
        sentences = []
        seen = set()
        for summary in summaries:
            for sentence in split_sentences(summary):
                sentence = sentence.strip()
                if not sentence:
                    continue
                key = sentence.lower().rstrip(".")
                if key not in seen:
                    seen.add(key)
                    sentences.append(sentence)
                if sum(len(item.split()) for item in sentences) >= target_words:
                    return " ".join(sentences)
        return " ".join(sentences)

    return "No summary available."
