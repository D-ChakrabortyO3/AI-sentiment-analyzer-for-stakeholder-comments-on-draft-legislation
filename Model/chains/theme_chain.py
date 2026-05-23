"""
chains/theme_chain.py
----------------------
Runs zero-shot theme classification LOCALLY using a pipeline.
Model: typeform/distilbert-base-uncased-mnli (fast & lightweight)
"""

import torch
from transformers import pipeline
from functools import lru_cache

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import THEME_LABELS

@lru_cache(maxsize=1)
def get_theme_pipeline():
    device = 0 if torch.cuda.is_available() else -1
    return pipeline(
        "zero-shot-classification",
        model="typeform/distilbert-base-uncased-mnli",
        device=device,
        truncation=True
    )


def run_theme_detection(text: str, candidate_labels: list[str] | None = None) -> dict:
    """
    Executes local zero-shot theme classification and parses the result.
    """
    if not text or not text.strip():
        return {"themes": []}

    pipe = get_theme_pipeline()
    
    try:
        # Pipeline returns dict like: {'labels': ['A', 'B'], 'scores': [0.9, 0.8]}
        labels_to_score = candidate_labels or THEME_LABELS
        labels_to_score = [label for label in labels_to_score if str(label).strip()]
        if not labels_to_score:
            return {"themes": []}

        result = pipe(text, candidate_labels=labels_to_score, multi_label=True)
        themes = []
        if isinstance(result, dict):
            labels = result.get("labels", [])
            scores = result.get("scores", [])
            for label, score in zip(labels, scores):
                themes.append({"label": str(label), "score": round(float(score), 4)})
        
        themes.sort(key=lambda x: x["score"], reverse=True)
        return {"themes": themes}
    except Exception as e:
        print(f"Error in local theme model: {e}")
        return {"themes": []}
