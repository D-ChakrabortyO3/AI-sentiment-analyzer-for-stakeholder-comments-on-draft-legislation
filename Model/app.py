"""
AI-powered sentiment analyzer Streamlit app.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
import time
import warnings
from collections import Counter
from datetime import datetime

# Force UTF-8 stdout/stderr on Windows
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import torch

torch.set_num_threads(1)

warnings.filterwarnings("ignore", message=".*xla_device.*")
warnings.filterwarnings("ignore", category=UserWarning, module="transformers")

try:
    from transformers.utils import logging as hf_logging

    hf_logging.set_verbosity_error()
except Exception:
    pass

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from chains.report_generator import format_summary_markdown


MODEL_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, MODEL_DIR)
load_dotenv(os.path.join(MODEL_DIR, ".env"), override=True)


st.set_page_config(
    page_title="AI Sentiment Analyzer",
    page_icon=":bar_chart:",
    layout="wide",
    initial_sidebar_state="expanded",
)


def pick_csv_columns(uploaded_file) -> list[str]:
    if not uploaded_file or not uploaded_file.name.lower().endswith(".csv"):
        return []

    try:
        frame = pd.read_csv(uploaded_file, nrows=0)
        uploaded_file.seek(0)
        return list(frame.columns)
    except Exception:
        uploaded_file.seek(0)
        return []


def save_upload_to_temp(uploaded_file) -> str:
    suffix = os.path.splitext(uploaded_file.name)[1] or ".txt"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        temp_file.write(uploaded_file.getvalue())
        return temp_file.name






def render_sentiment(label: str, score: float) -> None:
    label = label.lower()
    if label == "positive":
        st.success(f"Positive ({score:.0%})")
    elif label == "negative":
        st.error(f"Negative ({score:.0%})")
    else:
        st.info(f"Neutral ({score:.0%})")


def render_streamed_markdown(text: str) -> None:
    """Render markdown text with a typewriter streaming effect."""
    placeholder = st.empty()
    displayed = ""
    for char in text:
        displayed += char
        placeholder.markdown(displayed)


def speech_text_from_summary(summary: str) -> str:
    # Strip bullet markers (-, *, •) from the start of lines for clean TTS
    text = re.sub(r"(?m)^\s*[-*\u2022]\s*", "", summary)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


with st.sidebar:
    st.header("Input")

    input_mode = st.radio("Source", ["Upload file", "YouTube URL", "Raw Text"], horizontal=True)
    uploaded_file = None
    youtube_url = ""
    raw_text = ""
    source_column = None

    if input_mode == "Upload file":
        uploaded_file = st.file_uploader("Upload CSV, PDF, or TXT", type=["csv", "pdf", "txt"])
        columns = pick_csv_columns(uploaded_file)
        if columns:
            preferred = next(
                (column for column in columns if column.lower() in {"comment", "feedback", "text", "review", "message", "content"}),
                columns[0],
            )
            source_column = st.selectbox("CSV text column", columns, index=columns.index(preferred))
    elif input_mode == "YouTube URL":
        youtube_url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...")
    else:
        raw_text = st.text_area("Enter text to analyze", height=200, placeholder="Paste or type your text here...")

    st.divider()
    st.header("AI Models")
    groq_ready = bool(os.getenv("GROQ_API_KEY", "").strip())
    if groq_ready:
        st.caption("Groq streaming is used for the full summary. Adaptive chunking is automatic.")
    else:
        st.caption("Groq API key is missing. Local summarization will be used as fallback.")

    analyze_button = st.button("Run AI Analysis", type="primary", use_container_width=True)


st.title("AI Sentiment Analyzer")
st.caption("Dynamic model-based summary, sentiment, keywords, and themes.")

if not analyze_button and "analysis_results" not in st.session_state:
    st.info("Upload a file, enter a YouTube URL, or paste raw text, then click Run AI Analysis.")
    st.stop()


if analyze_button:
    temp_path = None
    try:
        if input_mode == "Upload file":
            if not uploaded_file:
                st.warning("Please upload a file first.")
                st.stop()
            temp_path = save_upload_to_temp(uploaded_file)
            source = temp_path
            source_name = uploaded_file.name
        elif input_mode == "YouTube URL":
            if not youtube_url.strip():
                st.warning("Please enter a YouTube URL first.")
                st.stop()
            source = youtube_url.strip()
            source_name = "YouTube transcript"
        else:
            if not raw_text.strip():
                st.warning("Please enter some text first.")
                st.stop()
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode="w", encoding="utf-8") as temp_file:
                temp_file.write(raw_text.strip())
                temp_path = temp_file.name
            source = temp_path
            source_name = "Raw Text"

        streamed_summary = None

        with st.status("Preparing documents...", expanded=True) as status:
            from chains.pipeline import load_and_split_documents
            chunks = load_and_split_documents(source, source_column)
            if not chunks:
                st.warning("No readable text was found.")
                st.stop()

            from chains.report_generator import run_ai_pipeline, build_report
            
            progress_bar = st.progress(0)
            def _update_progress(idx, total, phase):
                if phase == "start":
                    status.update(label=f"Analyzing chunk {idx} of {total}...", state="running")
                elif phase == "end":
                    progress_bar.progress(idx / total)
                    
            results = run_ai_pipeline(chunks, on_progress=_update_progress)
            full_text = " ".join(row.get("text", "") for row in results)
            source_word_count = len(full_text.split())

            if groq_ready:
                status.update(label="Running Map-Reduce summary via Groq (Reduce step only)...", state="running")
                try:
                    from chains.langgraph_summary import run_langgraph_summary
                    chunk_texts = [row.get("text", "") for row in results if row.get("text", "").strip()]
                    # Pass locally-generated chunk summaries so Groq only needs ONE reduce call
                    chunk_summaries = [row.get("summary", "") for row in results]
                    streamed_summary = run_langgraph_summary(chunk_texts, chunk_summaries=chunk_summaries)
                except Exception as exc:
                    st.error(f"Groq API Error: {exc}")
                    streamed_summary = f"Summary generation failed due to API Error:\n\n{exc}"

            report = build_report(
                results,
                summary_backend="groq" if streamed_summary else "local",
                streamed_summary=streamed_summary,
            )
            status.update(label="AI analysis complete", state="complete", expanded=False)

        st.session_state["analysis_results"] = {
            "source_name": source_name,
            "processed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "results": results,
            "report": report,
        }
        st.session_state["stream_summary_once"] = streamed_summary is None
    except Exception as exc:
        st.error(f"Analysis failed: {exc}")
        st.stop()
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)


state = st.session_state["analysis_results"]
results = state["results"]
report = state["report"]
sentiments = report["sentiments"]
total = len(results)

st.subheader(state["source_name"])
st.caption(f"Processed at {state['processed_at']}")

metric_cols = st.columns(4)
metric_cols[0].metric("Words", report.get("source_word_count", 0))
metric_cols[1].metric("Positive", sentiments["positive"])
metric_cols[2].metric("Neutral", sentiments["neutral"])
metric_cols[3].metric("Negative", sentiments["negative"])

st.divider()

summary_col, sentiment_col = st.columns([2, 1])

with summary_col:
    summary_title_col, audio_button_col = st.columns([3, 1])
    with summary_title_col:
        st.subheader("Summary")
    with audio_button_col:
        generate_audio = st.button("Generate audio", use_container_width=True)

    summary_markdown = report.get("summary_markdown") or format_summary_markdown(report["summary"])
    if st.session_state.pop("stream_summary_once", False):
        render_streamed_markdown(summary_markdown)
    else:
        st.markdown(summary_markdown)
    st.caption(f"Summary length: {report.get('summary_word_count', 0)} words")

    if generate_audio:
        from chains.tts_chain import hf_tts_is_configured, text_to_speech

        if not hf_tts_is_configured():
            st.info("HF token is not configured. Trying offline Windows speech instead.")
        else:
            st.caption("Uses Kokoro first; falls back automatically if provider credits are unavailable.")

        with st.spinner("Generating audio..."):
            try:
                audio = text_to_speech(speech_text_from_summary(report["summary"]))
                st.audio(audio, format="audio/wav")
                st.download_button(
                    "Download audio",
                    data=audio,
                    file_name="summary_audio.wav",
                    mime="audio/wav",
                )
            except Exception as exc:
                st.error(f"Text-to-speech failed: {exc}")

with sentiment_col:
    st.subheader("Sentiment Distribution")
    
    # Donut Chart for overall distribution
    colors = {"positive": "#10b981", "neutral": "#6b7280", "negative": "#ef4444"}
    dist_df = pd.DataFrame([
        {"Sentiment": k.capitalize(), "Count": v} 
        for k, v in sentiments.items() if v > 0
    ])
    if not dist_df.empty:
        fig_donut = px.pie(
            dist_df, values="Count", names="Sentiment", hole=0.6,
            color="Sentiment", 
            color_discrete_map={"Positive": "#10b981", "Neutral": "#6b7280", "Negative": "#ef4444"}
        )
        fig_donut.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            showlegend=False,
            height=200,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        fig_donut.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig_donut, use_container_width=True, config={'displayModeBar': False})
    else:
        st.caption("No sentiment data available.")

    # Render dominant text as fallback
    dominant = max(sentiments, key=sentiments.get) if total else "neutral"
    st.caption(f"**Dominant:** {dominant.capitalize()}")

st.divider()

# Sentiment Timeline Chart
timeline = report.get("sentiment_timeline", [])
if len(timeline) > 0:
    st.subheader("Sentiment Timeline")
    st.caption("Shows how the sentiment and intensity fluctuate throughout the document or video.")
    
    tl_df = pd.DataFrame(timeline)
    tl_df["Chunk"] = range(1, len(tl_df) + 1)
    
    # Map label to a Y value for the chart line (-1 to 1)
    def label_to_val(row):
        if "weighted_score" in row and pd.notna(row["weighted_score"]):
            return row["weighted_score"]
        # Fallback for old cached data
        if row["label"] == "positive": return row["score"]
        if row["label"] == "negative": return -row["score"]
        return 0.0
    tl_df["Value"] = tl_df.apply(label_to_val, axis=1)
    
    fig_line = px.line(
        tl_df, x="Chunk", y="Value", 
        markers=True,
        color_discrete_sequence=["#3b82f6"]
    )
    
    # Add colored background zones for visual clarity
    fig_line.add_hrect(y0=0.2, y1=1.0, fillcolor="#10b981", opacity=0.1, line_width=0)
    fig_line.add_hrect(y0=-0.2, y1=0.2, fillcolor="#6b7280", opacity=0.05, line_width=0)
    fig_line.add_hrect(y0=-1.0, y1=-0.2, fillcolor="#ef4444", opacity=0.1, line_width=0)

    fig_line.update_layout(
        height=250,
        margin=dict(t=10, b=10, l=10, r=10),
        xaxis_title="Timeline (Chunks)",
        yaxis_title="Sentiment Intensity",
        yaxis=dict(range=[-1.1, 1.1], tickvals=[-1, 0, 1], ticktext=["Negative", "Neutral", "Positive"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_line, use_container_width=True, config={'displayModeBar': False})

st.divider()

theme_col, keyword_col = st.columns(2)

with theme_col:
    st.subheader("Themes")
    if report["themes"]:
        for theme in report["themes"]:
            st.write(f"- {theme}")
    else:
        st.caption("No themes produced.")

with keyword_col:
    st.subheader("Tags")
    if report["keywords"]:
        st.write(", ".join(report["keywords"]))
    else:
        st.caption("No keywords produced.")

st.divider()

st.subheader("Know More About the Content")
st.caption("Answers from the uploaded/YouTube content first. If not enough context is found, it searches DuckDuckGo.")

with st.form("content_qa_form"):
    user_question = st.text_input("Ask a question", placeholder="What is the main issue discussed?")
    submitted_question = st.form_submit_button("Ask")

if submitted_question and user_question.strip():
    from chains.qa_chain import answer_question
    from chains.report_generator import build_document_context

    # Use compact chunk summaries as context — much smaller than raw transcript
    # while still covering the full document content.
    document_context = build_document_context(results)
    with st.spinner("Checking the content first..."):
        try:
            qa_result = answer_question(user_question, document_context, allow_web_search=True)
            source = qa_result.get("source", "none")
            if source == "document":
                st.success("Answered from the provided content")
            elif source == "web":
                st.info("Answered using DuckDuckGo fallback")
            else:
                st.warning("Not enough information found")

            st.write(qa_result.get("answer", ""))

            search_results = qa_result.get("search_results", [])
            if search_results:
                with st.expander("Search results used", expanded=False):
                    for item in search_results:
                        title = item.get("title", "Result")
                        href = item.get("href", "")
                        body = item.get("body", "")
                        if href:
                            st.markdown(f"- [{title}]({href})")
                        else:
                            st.write(f"- {title}")
                        if body:
                            st.caption(body)
        except Exception as exc:
            st.error(f"Question answering failed: {exc}")
