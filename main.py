from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from database.connection import init_db
from config import MONGO_URI, DB_NAME
from model.inference import emotion_detector
from routes.emotion import router as emotion_router
from routes.search import router as search_router
from routes.hadith import router as hadith_router
from routes.auth import router as auth_router
from routes.user import router as user_router
import sys
import logging

# ---------------------- FastAPI Application Initialization ----------------------

app = FastAPI(title="Ruhi")

# ---------------------- CORS Configuration ----------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Allow frontend requests from Vite dev server
    allow_credentials=True,  # Enable support for credentials (cookies, sessions)
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all request headers
)

# ---------------------- Logging Configuration ----------------------

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# ---------------------- Database Configuration ----------------------
client = None  # Global variable for MongoDB client instance

# ---------------------- Startup Event: Initialize Database ----------------------

@app.on_event("startup")
async def startup_db():
    global client
    try:
        client = await init_db(MONGO_URI, DB_NAME)
        print("✅ Database initialized")
    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")
        raise

# ---------------------- API Route Registration ----------------------

app.include_router(emotion_router, prefix="/api/emotion")  # Register emotion detection routes
app.include_router(search_router, prefix="/api/search")  # Register search functionality routes
app.include_router(hadith_router, prefix="/api/hadith")
app.include_router(auth_router, prefix="/api/auth")
app.include_router(user_router, prefix="/api/user")

# ---------------------- Shutdown Event: Cleanup Resources ----------------------

@app.on_event("shutdown")
async def shutdown_event():
    """
    Handles cleanup operations when FastAPI shuts down.
    - Closes the MongoDB connection.
    - Releases GPU memory allocated for the emotion detection model.
    """
    if client:
        client.close()  # Close MongoDB client connection
    
    emotion_detector.cleanup()  # Free GPU memory used by the model
    print("❌ Resources released")  # Log confirmation message

# ---------------------- Health Check Endpoint ----------------------

@app.get("/", summary="API Health Check", tags=["Monitoring"])
async def health_check():
    """
    Comprehensive health check endpoint.
    """
    return {
        "status": "API operational",
        "database": {
            "connected": client is not None,
            "path": "MongoDB Atlas",
            "collections": ["quran_verses", "hadiths", "duas"]
        },
        "system": {
            "gpu_available": False,
            "python_version": sys.version.split()[0]
        }
    }