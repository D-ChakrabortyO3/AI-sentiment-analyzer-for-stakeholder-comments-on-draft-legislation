"""
chains/sentiment_chain.py
--------------------------
Runs sentiment classification LOCALLY using a pipeline.
Model: cardiffnlp/twitter-roberta-base-sentiment-latest
"""

import torch
from transformers import pipeline
from functools import lru_cache


@lru_cache(maxsize=1)
def get_sentiment_pipeline():
    device = 0 if torch.cuda.is_available() else -1
    return pipeline(
        "text-classification",
        model="cardiffnlp/twitter-roberta-base-sentiment-latest",
        device=device,
        truncation=True,
        max_length=512
    )


def run_sentiment(text: str) -> dict:
    """
    Executes local sentiment analysis and parses the result.
    """
    if not text or not text.strip():
        return {"label": "neutral", "score": 0.5, "reasoning": "Empty text"}

    pipe = get_sentiment_pipeline()
    
    try:
        # Normalize the pipeline output — it can return 3 different shapes:
        #   dict:              {"label": "positive", "score": 0.9}   (single item)
        #   flat list:         [{"label": "positive", "score": 0.9}, ...]
        #   nested list:       [[{"label": "positive", "score": 0.9}, ...]]
        result = pipe(text, top_k=None)
        if isinstance(result, dict):
            items = [result]
        elif isinstance(result, list) and len(result) > 0 and isinstance(result[0], list):
            items = result[0]
        elif isinstance(result, list) and len(result) > 0 and isinstance(result[0], dict):
            items = result
        else:
            raise ValueError(f"Unexpected pipeline output shape: {type(result)}")

        scores = {item["label"].lower().strip(): float(item["score"]) for item in items}
        label_map = {
            "positive": "positive",
            "negative": "negative",
            "neutral":  "neutral",
            "label_0":  "negative",
            "label_1":  "neutral",
            "label_2":  "positive",
        }
        
        mapped_scores = {"positive": 0.0, "neutral": 0.0, "negative": 0.0}
        for k, v in scores.items():
            mapped_label = label_map.get(k, "neutral")
            mapped_scores[mapped_label] += v
            
        # The dominant label
        dominant_label = max(mapped_scores, key=mapped_scores.get)
        dominant_score = mapped_scores[dominant_label]
        
        # Calculate dynamic continuous score between -1 and 1
        # Positive pushes towards 1, Negative pushes towards -1
        weighted_score = mapped_scores["positive"] - mapped_scores["negative"]

        return {
            "label": dominant_label,
            "score": round(dominant_score, 4),
            "weighted_score": round(weighted_score, 4),
            "reasoning": f"Model confidence: {dominant_score:.0%}",
        }
    except Exception as e:
        print(f"Error in local sentiment model: {e}")
        return {"label": "neutral", "score": 0.5, "weighted_score": 0.0, "reasoning": ""}
