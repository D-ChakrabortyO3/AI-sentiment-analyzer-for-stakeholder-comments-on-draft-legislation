import sys
import os
from fastapi import UploadFile, File
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from Model.chains.pipeline import load_and_split_documents
from Model.chains.sentiment_chain import run_sentiment
from Model.chains.summary_chain import run_summary
from Model.chains.keyword_chain import run_keyword_extraction as extract_keywords


def build_summary(text: str) -> str:
    if not text or not text.strip():
        return "No summary available."

    if len(text.split()) < 30:
        return text

    return run_summary(text).get("summary", "").strip()


def ask_from_context(question: str, context: str) -> dict:
    model_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Model"))
    if model_dir not in sys.path:
        sys.path.append(model_dir)

    from Model.chains.qa_chain import answer_question

    return answer_question(
        question=question,
        document_context=context,
        allow_web_search=False,
    )


def build_sentiment_timeline(results: list[dict], chunks=None) -> list[dict]:
    timeline = []
    for index, result in enumerate(results, start=1):
        chunk_text = ""
        if chunks and index <= len(chunks):
            chunk_text = chunks[index - 1].page_content

        timeline.append({
            "chunk": index,
            "label": result.get("label", "neutral"),
            "score": result.get("score", 0.5),
            "weighted_score": result.get("weighted_score", 0.0),
            "text": chunk_text,
        })
    return timeline


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "Backend working"}

@app.post("/chunks")
def get_chunks(data: dict):

    source = data["source"]

    try:
     chunks = load_and_split_documents(source)

    except Exception as e:
     return {
        "error": str(e)
    }
    # Combine first few chunks for summary/topics
    combined_text = " ".join(
        chunk.page_content for chunk in chunks
    )

    # Generate summary
    summary = build_summary(combined_text)

    # Generate keywords/topics
    topics = extract_keywords(combined_text)


    positive = 0
    neutral = 0
    negative = 0

    total_score = 0
    sentiment_results = []

    for chunk in chunks:

        text = chunk.page_content

        result = run_sentiment(text)
        sentiment_results.append(result)

        total_score += result["score"]

        if result["label"] == "positive":
            positive += 1

        elif result["label"] == "neutral":
            neutral += 1

        else:
            negative += 1

    total = positive + neutral + negative

    positive_percent = round((positive / total) * 100)
    neutral_percent = round((neutral / total) * 100)
    negative_percent = round((negative / total) * 100)

    overall_score = round(total_score / total * 100)

    if positive >= neutral and positive >= negative:
        overall_label = "positive"

    elif neutral >= positive and neutral >= negative:
        overall_label = "neutral"

    else:
        overall_label = "negative"

    return {
        "label": overall_label,
        "score": overall_score / 100,
        "positive": positive_percent,
        "neutral": neutral_percent,
        "negative": negative_percent,
        "summary": summary,
        "topics": topics,
        "qa_context": combined_text,
        "sentiment_timeline": build_sentiment_timeline(sentiment_results, chunks),
    }
@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...)
):

    try:

        # CREATE TEMP FOLDER
        os.makedirs(
            "temp",
            exist_ok=True
        )

        # FILE VALIDATION
        allowed_extensions = [
            ".pdf",
            ".csv",
            ".txt"
        ]

        ext = os.path.splitext(
            file.filename
        )[1].lower()

        if ext not in allowed_extensions:

            return {
                "error": "Unsupported file type"
            }

        # SAVE FILE LOCATION
        file_location = (
            f"temp/{file.filename}"
        )

        # WRITE FILE
        with open(
            file_location,
            "wb"
        ) as f:

            f.write(
                await file.read()
            )

        # LOAD + SPLIT DOCUMENT
        chunks = load_and_split_documents(
            file_location
        )

        # COMBINE TEXT
        combined_text = " ".join(
            chunk.page_content
            for chunk in chunks
        )

        # SUMMARY
        summary = build_summary(combined_text)
        # KEYWORDS
        topics = extract_keywords(
            combined_text
        )

        # SENTIMENT COUNTERS
        positive = 0
        neutral = 0
        negative = 0

        total_score = 0
        sentiment_results = []

        # SENTIMENT ANALYSIS
        for chunk in chunks:

            text = chunk.page_content

            result = run_sentiment(text)
            sentiment_results.append(result)

            total_score += result["score"]

            if result["label"] == "positive":
                positive += 1

            elif result["label"] == "neutral":
                neutral += 1

            else:
                negative += 1

        total = (
            positive
            + neutral
            + negative
        )

        # PERCENTAGES
        positive_percent = round(
            (positive / total) * 100
        )

        neutral_percent = round(
            (neutral / total) * 100
        )

        negative_percent = round(
            (negative / total) * 100
        )

        # OVERALL SCORE
        overall_score = round(
            total_score / total * 100
        )

        # OVERALL LABEL
        if (
            positive >= neutral
            and positive >= negative
        ):

            overall_label = "positive"

        elif (
            neutral >= positive
            and neutral >= negative
        ):

            overall_label = "neutral"

        else:

            overall_label = "negative"

        # FINAL RESPONSE
        return {

            "label": overall_label,

            "score": overall_score / 100,

            "positive": positive_percent,

            "neutral": neutral_percent,

            "negative": negative_percent,

            "summary": summary,

            "topics": topics,

            "qa_context": combined_text,

            "sentiment_timeline": build_sentiment_timeline(sentiment_results, chunks),
        }

    except Exception as e:

        return {
            "error": str(e)
        }


@app.post("/hello")
def hello(data: dict):

    name = data["name"]

    return {
        "message": f"Hello {name}"
    }


@app.post("/ask")
def ask_question(data: dict):
    question = str(data.get("question", "")).strip()
    context = str(data.get("context", "")).strip()

    if not question:
        return {
            "error": "Question is required"
        }

    if not context:
        return {
            "error": "Analyze a document before asking questions"
        }

    try:
        result = ask_from_context(question, context)
        return {
            "answer": result.get("answer", ""),
            "source": result.get("source", "document"),
            "search_results": result.get("search_results", []),
        }

    except Exception as e:
        return {
            "error": str(e)
        }
