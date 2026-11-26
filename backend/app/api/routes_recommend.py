import asyncio
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query

from app.core.database import db_get_favourites, db_get_watched, db_get_ratings
from app.core.auth import get_current_user
from app.api.routes_movies import get_recommender
from app.engine.hybrid_recommender import HybridMovieRecommender
from app.services.tmdb_service import tmdb_service

router = APIRouter(prefix="/recommendations", tags=["Recommendations Engine"])


async def enrich_cards(cards: List[dict]) -> List[dict]:
    """
    Concurrently resolves posters and synopses with persistent caching.
    """
    async def _enrich_single(c):
        meta = await tmdb_service.fetch_movie_metadata(
            movie_id=c['movieId'],
            clean_title=c['clean_title'],
            year=c.get('year'),
            genres=c.get('genres')
        )
        c['poster_url'] = meta['poster_url']
        c['overview'] = meta['overview']
        return c

    return await asyncio.gather(*[_enrich_single(c) for c in cards])


@router.get("/feed")
async def get_balanced_feed(
    genres: Optional[str] = Query(None, description="Comma-separated genres for guest users"),
    user: Optional[Dict[str, Any]] = Depends(get_current_user),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    """
    Primary 50/50 Balanced Recommendation Feed:
    - 50% Long-Tail Discoveries (10 films)
    - 50% Highly Rated Movies (10 films)
    - Zero duplicates across groups
    """
    user_genres = []
    user_ratings = {}
    user_favs = []
    user_watched = []

    if user:
        user_genres = user.get("genres", [])
        fav_rows = db_get_favourites(user["id"])
        user_favs = [f["movie_id"] for f in fav_rows]

        watched_rows = db_get_watched(user["id"])
        user_watched = [w["movie_id"] for w in watched_rows]

        rating_rows = db_get_ratings(user["id"])
        user_ratings = {r["movie_id"]: r["rating"] for r in rating_rows}

    if genres:
        param_genres = [g.strip() for g in genres.split(",") if g.strip()]
        user_genres = list(set(user_genres + param_genres))

    if not user_genres and not user_favs:
        user_genres = ["Sci-Fi", "Drama", "Thriller"]

    feed_data = engine.get_balanced_50_50_recommendations(
        user_genres=user_genres,
        user_ratings=user_ratings,
        user_favourite_ids=user_favs,
        user_watched_ids=user_watched,
        target_count=20
    )

    enriched_tail, enriched_high, enriched_mixed = await asyncio.gather(
        enrich_cards(feed_data["long_tail_discoveries"]),
        enrich_cards(feed_data["highly_rated_movies"]),
        enrich_cards(feed_data["mixed_feed"])
    )

    return {
        "long_tail_discoveries": enriched_tail,
        "highly_rated_movies": enriched_high,
        "mixed_feed": enriched_mixed
    }


@router.get("/long-tail")
async def get_long_tail_only(
    genres: Optional[str] = Query(None),
    user: Optional[Dict[str, Any]] = Depends(get_current_user),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    """
    Dedicated Long-Tail Discoveries feed.
    """
    user_genres = user.get("genres", []) if user else []
    if genres:
        user_genres = list(set(user_genres + [g.strip() for g in genres.split(",") if g.strip()]))
    if not user_genres:
        user_genres = ["Sci-Fi", "Drama", "Thriller"]

    res = engine.get_balanced_50_50_recommendations(
        user_genres=user_genres,
        user_ratings={},
        user_favourite_ids=[],
        user_watched_ids=[],
        target_count=24
    )
    return await enrich_cards(res["long_tail_discoveries"])


@router.get("/highly-rated")
async def get_highly_rated_only(
    genres: Optional[str] = Query(None),
    user: Optional[Dict[str, Any]] = Depends(get_current_user),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    """
    Dedicated Highly Rated Movies feed.
    """
    user_genres = user.get("genres", []) if user else []
    if genres:
        user_genres = list(set(user_genres + [g.strip() for g in genres.split(",") if g.strip()]))
    if not user_genres:
        user_genres = ["Drama", "Sci-Fi", "Crime"]

    res = engine.get_balanced_50_50_recommendations(
        user_genres=user_genres,
        user_ratings={},
        user_favourite_ids=[],
        user_watched_ids=[],
        target_count=24
    )
    return await enrich_cards(res["highly_rated_movies"])


@router.get("/genre/{genre}")
async def get_by_genre(
    genre: str,
    top_k: int = Query(12, ge=4, le=30),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    results = engine.get_underrated_movies(genre=genre, min_quality=3.5, top_k=top_k)
    return await enrich_cards(results)


@router.get("/similar/{movie_id}")
async def get_similar(
    movie_id: int,
    top_k: int = Query(12, ge=4, le=30),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    results = engine.get_because_you_liked(movie_id=movie_id, top_k=top_k)
    return await enrich_cards(results)
