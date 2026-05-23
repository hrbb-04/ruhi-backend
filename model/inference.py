import os
import torch
import numpy as np
from transformers import AutoModelForSequenceClassification, AutoTokenizer
from config import HF_API_TOKEN, MODEL_REPO_ID
import atexit

EMOTION_LABELS = {
    0: "neutral",
    1: "sadness",
    2: "fear_anxiety",
    3: "happiness_gratitude",
    4: "anger",
    5: "regret_repentance"
}

class EmotionDetector:
    def __init__(self):
        # Use CPU since the free Space has no GPU
        self.device = torch.device("cpu")
        print(f"Loading model from Hugging Face Hub: {MODEL_REPO_ID} ...")
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_REPO_ID, use_auth_token=HF_API_TOKEN)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            MODEL_REPO_ID,
            use_auth_token=HF_API_TOKEN
        ).to(self.device)
        self.model.eval()
        print("Model loaded successfully.")
        atexit.register(self.cleanup)

    def detect_emotions(self, text: str, threshold: float = 0.5):
        inputs = self.tokenizer(
            text,
            padding=True,
            truncation=True,
            max_length=128,
            return_tensors="pt"
        ).to(self.device)

        with torch.no_grad():
            outputs = self.model(**inputs)
        probs = torch.sigmoid(outputs.logits).cpu().numpy()[0]

        return {
            EMOTION_LABELS[i]: float(prob)
            for i, prob in enumerate(probs)
            if prob > threshold
        }

    def cleanup(self):
        del self.model
        del self.tokenizer

# Create a global instance (this is what your main.py imports)
emotion_detector = EmotionDetector()