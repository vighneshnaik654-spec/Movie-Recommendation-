from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.database import (
    db_update_user_interests,
    db_get_favourites,
    db_add_favourite,
    db_remove_favourite,
    db_get_watched,
    db_mark_watched,
    db_unmark_watched,
    db_get_ratings,
    db_set_rating,
    db_delete_rating
)
from app.core.auth import require_current_user

router = APIRouter(prefix="/user", tags=["User Interests & Library"])


class InterestsUpdate(BaseModel):
    genres: List[str] = Field(default_factory=list)
    moods: List[str] = Field(default_factory=list)


class MovieActionRequest(BaseModel):
    movieId: int


class RatingRequest(BaseModel):
    movieId: int
    rating: float = Field(ge=0.5, le=5.0)


@router.get("/interests")
def get_user_interests(user: Dict[str, Any] = Depends(require_current_user)):
    return {
        "genres": user.get("genres", []),
        "moods": user.get("moods", [])
    }


@router.put("/interests")
def update_user_interests(req: InterestsUpdate, user: Dict[str, Any] = Depends(require_current_user)):
    db_update_user_interests(user["id"], req.genres, req.moods)
    return {
        "message": "Preferences updated successfully.",
        "genres": req.genres,
        "moods": req.moods
    }


@router.get("/favourites")
def get_favourites(user: Dict[str, Any] = Depends(require_current_user)):
    favs = db_get_favourites(user["id"])
    return [{"movieId": f["movie_id"], "added_at": str(f["added_at"])} for f in favs]


@router.post("/favourites")
def add_favourite(req: MovieActionRequest, user: Dict[str, Any] = Depends(require_current_user)):
    db_add_favourite(user["id"], req.movieId)
    return {"message": "Movie added to favourites.", "movieId": req.movieId}


@router.delete("/favourites/{movie_id}")
def remove_favourite(movie_id: int, user: Dict[str, Any] = Depends(require_current_user)):
    db_remove_favourite(user["id"], movie_id)
    return {"message": "Movie removed from favourites.", "movieId": movie_id}


@router.get("/watched")
def get_watched(user: Dict[str, Any] = Depends(require_current_user)):
    watched = db_get_watched(user["id"])
    return [{"movieId": w["movie_id"], "watched_at": str(w["watched_at"])} for w in watched]


@router.post("/watched")
def mark_watched(req: MovieActionRequest, user: Dict[str, Any] = Depends(require_current_user)):
    db_mark_watched(user["id"], req.movieId)
    return {"message": "Movie marked as watched.", "movieId": req.movieId}


@router.delete("/watched/{movie_id}")
def unmark_watched(movie_id: int, user: Dict[str, Any] = Depends(require_current_user)):
    db_unmark_watched(user["id"], movie_id)
    return {"message": "Movie removed from watched history.", "movieId": movie_id}


@router.get("/ratings")
def get_ratings(user: Dict[str, Any] = Depends(require_current_user)):
    ratings = db_get_ratings(user["id"])
    return [{"movieId": r["movie_id"], "rating": r["rating"], "updated_at": str(r["updated_at"])} for r in ratings]


@router.post("/ratings")
def submit_rating(req: RatingRequest, user: Dict[str, Any] = Depends(require_current_user)):
    db_set_rating(user["id"], req.movieId, req.rating)
    return {"message": "Rating saved successfully.", "movieId": req.movieId, "rating": req.rating}


@router.delete("/ratings/{movie_id}")
def delete_rating(movie_id: int, user: Dict[str, Any] = Depends(require_current_user)):
    db_delete_rating(user["id"], movie_id)
    return {"message": "Rating deleted.", "movieId": movie_id}
