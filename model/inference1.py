# Import necessary libraries
from transformers import AutoModelForSequenceClassification, AutoTokenizer  # For loading pre-trained emotion model and tokenizer
import torch  # PyTorch for deep learning model operations
import numpy as np  # For handling numerical data
import os
import atexit  # For cleanup registration

# Define the path to the model files (current directory)
MODEL_PATH = os.path.dirname(os.path.abspath(__file__))  # Points to the folder containing inference.py
# Mapping of numerical labels (output of model) to human-readable emotion categories
EMOTION_LABELS = {
    0: "neutral",                # No strong emotion detected
    1: "sadness",                # Feeling of sorrow or unhappiness
    2: "fear_anxiety",           # Feeling of fear, stress, or nervousness
    3: "happiness_gratitude",    # Positive emotions like joy or thankfulness
    4: "anger",                  # Feeling of irritation or rage
    5: "regret_repentance"       # Feeling of guilt or seeking forgiveness
}

# Define a class to handle emotion detection
class EmotionDetector:
    def __init__(self):
        """
        Initializes the Emotion Detection Model:
        - Loads the tokenizer (converts text into a format the model understands).
        - Loads the trained deep learning model.
        - Moves the model to the available hardware (GPU if available, otherwise CPU).
        - Sets the model to evaluation mode (since we are only using it for inference, not training).
        """
        # Detect if GPU (CUDA) is available; otherwise, use CPU
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # Load the tokenizer from the saved model directory
        # The tokenizer converts input text into numerical tokens for model processing
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)

        # Load the trained emotion classification model from the saved directory
        # `AutoModelForSequenceClassification` is a pre-trained transformer model fine-tuned for classification tasks
        self.model = AutoModelForSequenceClassification.from_pretrained(
            MODEL_PATH,  # Path where trained model files are stored
            local_files_only=True  # Load model from local storage instead of downloading
        ).to(self.device)  # Move model to the selected device (CPU/GPU)

        # Set the model to evaluation mode (disables training-specific layers like dropout)
        self.model.eval()

        # Register cleanup for GPU resources
        atexit.register(self.cleanup)

    def detect_emotions(self, text: str, threshold: float = 0.5):
        """
        Processes user input text and returns detected emotions with confidence scores.

        Args:
            text (str): Input text from the user (sentence or paragraph).
            threshold (float): Minimum confidence score required for an emotion to be included in output.

        Returns:
            dict: A dictionary with emotions as keys and confidence scores as values.
                  Example Output: {"happiness_gratitude": 0.87, "neutral": 0.52}
        """
        # Tokenize the input text: Convert words into numerical representations
        inputs = self.tokenizer(
            text,             # User input text
            padding=True,     # Adds padding to ensure uniform input size
            truncation=True,  # Truncate long sentences to fit the model’s input size
            max_length=128,   # Maximum length of input (adjust based on model configuration)
            return_tensors="pt"  # Return PyTorch tensor format
        ).to(self.device)  # Move tokenized input to the selected device (CPU/GPU)

        # Disable gradient calculations (improves efficiency since we don’t need to update model weights)
        with torch.no_grad():
            outputs = self.model(**inputs)  # Get model predictions for the input text
        
        # Apply sigmoid function to convert raw model outputs (logits) into probabilities (0 to 1 range)
        probs = torch.sigmoid(outputs.logits).cpu().numpy()[0]

        # Create a dictionary with detected emotions and their confidence scores (only above the threshold)
        return {
            EMOTION_LABELS[i]: float(prob)  # Convert tensor value to a normal float
            for i, prob in enumerate(probs)  # Iterate through all emotion probabilities
            if prob > threshold  # Only include emotions that exceed the confidence threshold
        }
    
    def cleanup(self):
        """Explicitly release GPU resources"""
        if torch.cuda.is_available():
            # Move model to CPU first to properly release GPU memory
            self.model.to("cpu")
            # Delete model and tokenizer
            del self.model
            del self.tokenizer

# Initialize the model when the script is loaded (helps in reducing loading time during API calls)
emotion_detector = EmotionDetector()

if __name__ == "__main__":
    # Initialize the emotion detector
    detector = EmotionDetector()

    # Test the model on example text
    while True:
        # Get user input
        text = input("\nEnter text to analyze (or type 'exit' to quit): ")
        
        if text.lower() == "exit":
            print("Exiting...")
            break

        # Detect emotions
        emotions = detector.detect_emotions(text)

        # Display results
        if emotions:
            print("\nDetected Emotions:")
            for emotion, confidence in emotions.items():
                print(f"- {emotion}: {confidence:.4f}")
        else:
            print("\nNo strong emotions detected.")