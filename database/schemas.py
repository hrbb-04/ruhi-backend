# Import necessary libraries for defining the database schema
from enum import Enum  # Enum is used for defining constant values
from beanie import Document, Link  # Beanie is an ODM (Object-Document Mapper) for MongoDB
from pydantic import Field, ConfigDict  # Field is used for schema validation, ConfigDict for model config
from typing import List  # List type hint for defining array-like fields
from pymongo import IndexModel, ASCENDING  # IndexModel is used to create MongoDB indexes
#from backend.config import EMBEDDING_MODEL # Importing the embedding model name from the configuration
from enum import Enum  
from pymongo import IndexModel, TEXT
from datetime import datetime
from typing import Optional, List
import secrets
# ---------------------- Predefined Emotion Categories ----------------------

class EmotionEnum(str, Enum):
    NEUTRAL = "neutral"
    HAPPINESS_GRATITUDE = "happiness_gratitude"
    FEAR_ANXIETY = "fear_anxiety"
    SADNESS = "sadness"
    ANGER = "anger"
    REGRET_REPENTANCE = "regret_repentance"


# ---------------------- Base Model for Text Storage ----------------------

class BaseText(Document):  # Inherits from Beanie's Document class, making it a MongoDB document model
    """
    A base class for storing texts (Quranic verses, Hadith, Duas).
    Contains fields for English and Arabic text, emotion tags, source, and embedding vectors.
    """

    # English text of the verse, Hadith, or Dua (minimum length of 5 characters)
    english_text: str = Field(..., min_length=5)
    
    # Arabic text of the verse, Hadith, or Dua (minimum length of 5 characters)
    arabic_text: str = Field(..., min_length=5)

    # Emotion label for the text, stored as a string (must be one of the predefined emotions)
    emotion: EmotionEnum

    # The source of the text (e.g., Quran, Hadith reference, etc.), minimum length of 3 characters
    source: str = Field(..., min_length=3)

    # Precomputed embedding vector for semantic search (must be exactly 768 dimensions for models like BERT)
    embedding: List[float] = Field(..., min_items=768, max_items=768)

    # ---------------------- Indexing for Performance ----------------------
    
    # Define model configuration with indexing options
    model_config = ConfigDict(json_schema_extra={
        "indexes": [
            IndexModel([("emotion", ASCENDING)]),
            IndexModel([("embedding", "2dsphere")])  # For vector search
        ]
    })

# ---------------------- QuranVerse Model ----------------------

class QuranVerse(BaseText):
    """
    Model for storing Quranic verses, inherits all fields from BaseText.
    """
    class Settings:
        name = "quran_verses"  # Specifies the collection name in MongoDB

# ---------------------- Hadith Model ----------------------

class Hadith(BaseText):
    """
    Model for storing Hadith, inherits all fields from BaseText.
    """
    class Settings:
        name = "hadiths"  # Specifies the collection name in MongoDB

# ---------------------- Dua Model ----------------------

class Dua(BaseText):
    """
    Model for storing Duas, inherits all fields from BaseText.
    """
    class Settings:
        name = "duas"  # Specifies the collection name in MongoDB

class Theme(Document):
    name: str
    order: int
    chapters: List[int]  # Stores chapter numbers belonging to this theme
    
    class Settings:
        name = "themes"
        indexes = [
            IndexModel([("chapters", ASCENDING)])
        ]

class Chapter(Document):
    number: int = Field(..., alias="Chapter_Number")
    name: str = Field(..., alias="Chapter_English")
    theme: Link[Theme]
    
    class Settings:
        name = "chapters"
        indexes = [
            IndexModel([("Chapter_Number", ASCENDING)], unique=True)
        ]
        
class Section(Document):
    number: int = Field(..., alias="Section_Number")
    name: str = Field(..., alias="Section_English")
    chapter: Link[Chapter]
    
    class Settings:
        name = "sections"

class HadithSahih(Document):
    hadith_id: str = Field(..., unique=True)
    number: str  # Store original number as string
    text: str
    section: Link[Section]
    
    class Settings:
        name = "hadithsahih"
        indexes = [
            IndexModel([("hadith_id", ASCENDING)], unique=True),
            IndexModel([("text", TEXT)])      # <-- this creates the text index
        ]

class User(Document):
    name: str = Field(...)  # Added name field
    email: str = Field(..., unique=True)
    password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    reset_token: Optional[str] = Field(None)
    reset_token_expiry: Optional[datetime] = Field(None)

    class Settings:
        name = "users"
        indexes = [
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("reset_token", ASCENDING)])
        ]
