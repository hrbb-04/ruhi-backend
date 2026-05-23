# Import necessary modules from FastAPI and Pydantic
from fastapi import APIRouter, HTTPException  # APIRouter for defining API routes, HTTPException for error handling
from pydantic import BaseModel  # BaseModel for request validation

# Import the emotion detection model from the inference module
from model.inference import emotion_detector

# Create a new API router with a tag for Emotion Detection
router = APIRouter(tags=["Emotion Detection"])

# Define the request model using Pydantic
class EmotionRequest(BaseModel):
    text: str  # Define a required field 'text' that will contain the user input

# Define an API endpoint for emotion detection
@router.post("/detect")  # This endpoint handles POST requests to "/detect"
async def detect_emotion(request: EmotionRequest):  # Function receives request data in EmotionRequest format
    try:
        # Process the input text using the emotion detection model
        emotions = emotion_detector.detect_emotions(request.text)
        
        # Extract the emotion with the highest probability (primary emotion)
        # max(emotions.items(), key=lambda x: x[1]) finds the emotion with the highest score
        primary_emotion = max(emotions.items(), key=lambda x: x[1])[0] if emotions else None
        
        # Return the detected emotion as a JSON response
        return {"emotion": primary_emotion}
    except Exception as e:
        # If an error occurs during processing, return an HTTP 500 error with the error message
        raise HTTPException(status_code=500, detail=str(e))
