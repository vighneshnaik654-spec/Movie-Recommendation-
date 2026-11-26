from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.database import db_get_favourites
from app.core.auth import get_current_user
from app.api.routes_movies import get_recommender
from app.services.llm_service import MovieChatAssistant

router = APIRouter(prefix="/chat", tags=["AI Movie Assistant"])

_assistant_instance: Optional[MovieChatAssistant] = None

def get_assistant(recommender=Depends(get_recommender)) -> MovieChatAssistant:
    global _assistant_instance
    if _assistant_instance is None:
        _assistant_instance = MovieChatAssistant(recommender)
    return _assistant_instance


class ChatMessageRequest(BaseModel):
    message: str
    history: Optional[List[dict]] = []


@router.post("")
async def chat_with_assistant(
    req: ChatMessageRequest,
    user: Optional[Dict[str, Any]] = Depends(get_current_user),
    assistant: MovieChatAssistant = Depends(get_assistant)
):
    user_genres = []
    user_favs = []

    if user:
        user_genres = user.get("genres", [])
        fav_rows = db_get_favourites(user["id"])
        user_favs = [f["movie_id"] for f in fav_rows]

    response = await assistant.chat(
        message=req.message,
        user_genres=user_genres,
        user_favourite_ids=user_favs,
        chat_history=req.history
    )
    return response
