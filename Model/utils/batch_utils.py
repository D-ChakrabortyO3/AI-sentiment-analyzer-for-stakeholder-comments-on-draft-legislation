"""
utils/batch_utils.py
---------------------
Handles processing multiple documents and aggregating results.
"""

from collections import Counter


def aggregate_results(results: list[dict]) -> dict:
    """
    Computes aggregate statistics across all document results.
    Also builds a combined full summary by stitching chunk summaries.

    Args:
        results: List of per-document result dicts.

    Returns:
        dict with sentiment_distribution, top_themes, top_keywords, combined_summary
    """
    sentiment_counts = Counter()
    all_themes = Counter()
    all_keywords = []
    summaries = []
    sentiment_timeline = []

    for r in results:
        # Sentiment distribution and timeline
        sentiment_dict = r.get("sentiment", {})
        label = sentiment_dict.get("label", "neutral")
        score = sentiment_dict.get("score", 0.5)
        sentiment_counts[label] += 1
        sentiment_timeline.append({"label": label, "score": score})

        # Theme counts
        for theme in r.get("themes", []):
            all_themes[theme.get("label", "")] += 1

        # Keyword collection
        all_keywords.extend(r.get("keywords", []))

        # Collect non-empty summaries
        s = r.get("summary", "").strip()
        if s and s not in ("Summary unavailable.", "Summary not available.", ""):
            summaries.append(s)

    # Top 3 themes
    top_themes = [t for t, _ in all_themes.most_common(3)]

    # Top 10 keywords by frequency
    keyword_counter = Counter(all_keywords)
    top_keywords = [k for k, _ in keyword_counter.most_common(10)]

    # Build combined summary: deduplicate consecutive near-identical sentences
    combined_summary = _build_combined_summary(summaries)

    return {
        "sentiment_distribution": {
            "positive": sentiment_counts.get("positive", 0),
            "neutral": sentiment_counts.get("neutral", 0),
            "negative": sentiment_counts.get("negative", 0),
        },
        "top_themes": top_themes,
        "top_keywords": top_keywords,
        "combined_summary": combined_summary,
        "chunk_summaries": summaries,
        "sentiment_timeline": sentiment_timeline,
    }


def _build_combined_summary(summaries: list[str]) -> str:
    """
    Joins per-chunk summaries into a coherent full-document summary.
    Deduplicates very similar consecutive sentences to avoid repetition.
    """
    if not summaries:
        return "No summary available."

    # Split each chunk summary into sentences and collect unique ones in order
    import re
    seen = set()
    sentences = []
    for chunk_summary in summaries:
        # Split on sentence boundaries
        parts = re.split(r'(?<=[.!?])\s+', chunk_summary.strip())
        for part in parts:
            part = part.strip()
            if not part:
                continue
            # Normalise for deduplication check (lowercase, strip punctuation)
            key = re.sub(r'[^a-z0-9 ]', '', part.lower()).strip()
            if key and key not in seen:
                seen.add(key)
                sentences.append(part)

    if not sentences:
        return "No summary available."

    # Group into bullet points (every ~2 sentences = one bullet)
    bullets = []
    for i in range(0, len(sentences), 2):
        pair = " ".join(sentences[i:i+2])
        bullets.append(pair)

    return "\n".join(f"• {b}" for b in bullets)
