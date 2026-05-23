import os
from dotenv import load_dotenv

load_dotenv()


EMBEDDING_MODEL = "paraphrase-mpnet-base-v2"

MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
#print(">>> Loaded MONGO_URI:", MONGO_URI)   # temporary debug line
DB_NAME = "quranic_guide"

# --- Hugging Face (new) ---
HF_API_TOKEN = os.getenv("HF_API_TOKEN")
MODEL_REPO_ID = os.getenv("MODEL_REPO_ID")

SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key")
ALGORITHM = "HS256"
SMTP_USER = os.getenv("SMTP_USER", "your-email@example.com")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "your-email-password")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.example.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))