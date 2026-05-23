from fastapi import APIRouter, HTTPException
from beanie import PydanticObjectId
from beanie.operators import In
from database.schemas import Theme, Chapter, Section, HadithSahih
from beanie.operators import Text

from bson.dbref import DBRef

router = APIRouter(tags=["Hadith Explorer"])

@router.get("/themes")
async def get_themes():
    return await Theme.find_all().sort("order").to_list()

@router.get("/chapters/{theme_id}")
async def get_chapters(theme_id: PydanticObjectId):
    theme = await Theme.get(theme_id)
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")
    
    # Fetch chapters by their numbers
    chapters = await Chapter.find(In(Chapter.number, theme.chapters)).to_list()
    return chapters

@router.get("/sections/{chapter_id}")
async def get_sections(chapter_id: PydanticObjectId):
    return await Section.find(Section.chapter.id == chapter_id).to_list()

@router.get("/hadiths/{section_id}")
async def get_hadiths(section_id: PydanticObjectId):
    hadiths = await HadithSahih.find(HadithSahih.section.id == section_id).sort("number").to_list()
    if not hadiths:
        raise HTTPException(status_code=404, detail="No hadiths found for this section")
    return hadiths


@router.get("/search")
async def search_hadiths(query: str):
    """
    1) Perform a text search on `text`.
    2) Project the textScore under "score", plus hadith_id, number, text, section.
    3) Sort by textScore, limit to 10.
    4) Convert ObjectId & DBRef to strings before returning.
    """
    # 1. Get the raw Motor collection
    collection = HadithSahih.get_motor_collection()

    # 2. Build a projection that includes:
    #    - textScore as "score"
    #    - hadith_id, number, text, section
    projection_doc = {
        "score": { "$meta": "textScore" },
        "hadith_id": 1,
        "number": 1,
        "text": 1,
        "section": 1
    }

    # 3. Execute the text search, sort, and limit
    cursor = collection.find(
        { "$text": { "$search": query } },
        projection_doc
    ).sort([("score", { "$meta": "textScore" })]).limit(10)

    raw_results = await cursor.to_list(length=10)

    if not raw_results:
        raise HTTPException(status_code=404, detail="No matching hadiths found")

    # 4. Post‐process each document so that ObjectId and DBRef become strings
    clean_results = []
    for doc in raw_results:
        # Base structure we always want
        clean_doc = {
            "_id": str(doc.get("_id")),
            "hadith_id": doc.get("hadith_id"),
            "number": doc.get("number"),
            "text": doc.get("text"),
            "score": doc.get("score")
        }

        # Convert "section": if it's a DBRef, store its id as string; else, just stringify whatever it is
        section_field = doc.get("section")
        if isinstance(section_field, DBRef):
            clean_doc["section"] = str(section_field.id)
        else:
            # Fallback: if not a DBRef, convert directly to string
            clean_doc["section"] = str(section_field)

        clean_results.append(clean_doc)

    return clean_results