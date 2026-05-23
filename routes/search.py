from fastapi import APIRouter, HTTPException
import numpy as np
from database.schemas import QuranVerse, Hadith, Dua, EmotionEnum
from sentence_transformers import SentenceTransformer
from pydantic import BaseModel 
from typing import List, Optional
from config import EMBEDDING_MODEL
import asyncio
import logging
import traceback

# Initialize logger
logger = logging.getLogger(__name__)
router = APIRouter()

# Response Models
class SearchResult(BaseModel):
    text: str
    arabic: str
    source: str
    similarity: float

class SearchResponse(BaseModel):
    verses: List[SearchResult]
    hadiths: List[SearchResult]
    duas: List[SearchResult]

# Projection Model to fix Beanie query
class TextProjection(BaseModel):
    english_text: str
    arabic_text: str
    source: str
    embedding: List[float]

# Load model from config
model = SentenceTransformer(EMBEDDING_MODEL)

class SearchRequest(BaseModel):
    user_text: str
    emotion: EmotionEnum

import random

async def search_collection(collection, emotion: EmotionEnum, embedding: List[float]):
    try:
        emotion_str = emotion.value

        # Query all entries with the target emotion
        query = collection.find(
            {"emotion": emotion_str},
            projection_model=TextProjection
        )
        entries = await query.to_list(length=100)

        if not entries:
            return []

        # Convert embeddings to numpy arrays
        embeddings = np.array([entry.embedding for entry in entries])
        input_vec = np.array(embedding)

        # Cosine similarity
        norms = np.linalg.norm(embeddings, axis=1) * np.linalg.norm(input_vec)
        similarities = np.dot(embeddings, input_vec) / np.where(norms < 1e-9, 1.0, norms)

        # Find top index and max similarity
        top_index = np.argmax(similarities)
        max_similarity = similarities[top_index]

        # Set a similarity threshold (you can tweak this)
        threshold = 0.5

        if max_similarity >= threshold:
            return [(entries[top_index], max_similarity)]
        else:
            # Return random entry from same emotion category
            random_entry = random.choice(entries)
            return [(random_entry, -1.0)]  # -1.0 means fallback, not similarity based

    except Exception as e:
        logger.error(f"Search error in {collection.__name__}:\n{traceback.format_exc()}")
        return []


@router.post("/", response_model=SearchResponse)
async def search_all(request: SearchRequest):
    try:
        logger.info(f"Search request - Emotion: {request.emotion}, Text: {request.user_text[:50]}...")
        
        # Generate embedding
        embedding = model.encode(
            request.user_text,
            convert_to_tensor=True
        ).cpu().numpy().tolist()

        # Parallel search
        verses, hadiths, duas = await asyncio.gather(
            search_collection(QuranVerse, request.emotion, embedding),
            search_collection(Hadith, request.emotion, embedding),
            search_collection(Dua, request.emotion, embedding)
        )

        return SearchResponse(
            verses=format_entries(verses),
            hadiths=format_entries(hadiths),
            duas=format_entries(duas)
        )
        
    except Exception as e:
        logger.error(f"Critical search error:\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Internal server error")

def format_entries(entries: list) -> List[SearchResult]:
    return [
        SearchResult(
            text=entry[0].english_text,
            arabic=entry[0].arabic_text,
            source=entry[0].source,
            similarity=round(float(entry[1]), 4) if entry[1] != -1.0 else 0.0
        )
        for entry in entries
    ]
