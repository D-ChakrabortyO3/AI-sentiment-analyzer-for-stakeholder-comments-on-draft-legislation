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
    if len(combined_text.split()) < 30:

       summary = combined_text

    else:

      summary = run_summary(
        combined_text
       )["summary"]

    # Generate keywords/topics
    topics = extract_keywords(combined_text)


    positive = 0
    neutral = 0
    negative = 0

    total_score = 0

    for chunk in chunks:

        text = chunk.page_content

        result = run_sentiment(text)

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
        if len(combined_text.split()) < 30:

          summary = combined_text

        else:

         summary = run_summary(
        combined_text
         )["summary"]
        # KEYWORDS
        topics = extract_keywords(
            combined_text
        )

        # SENTIMENT COUNTERS
        positive = 0
        neutral = 0
        negative = 0

        total_score = 0

        # SENTIMENT ANALYSIS
        for chunk in chunks:

            text = chunk.page_content

            result = run_sentiment(text)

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