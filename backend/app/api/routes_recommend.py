import asyncio
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query
from starlette.concurrency import run_in_threadpool

from app.core.database import db_get_favourites, db_get_watched, db_get_ratings
from app.core.auth import get_current_user
from app.api.routes_movies import get_recommender
from app.engine.hybrid_recommender import HybridMovieRecommender
from app.services.tmdb_service import tmdb_service

router = APIRouter(prefix="/recommendations", tags=["Recommendations Engine"])
METADATA_LOOKUP_TIMEOUT_SECONDS = 2.5


async def enrich_cards(cards: List[dict]) -> List[dict]:
    """
    Concurrently resolves posters and synopses with persistent caching.
    """
    async def _enrich_single(c):
        try:
            meta = await asyncio.wait_for(
                tmdb_service.fetch_movie_metadata(
                    movie_id=c['movieId'],
                    clean_title=c['clean_title'],
                    year=c.get('year'),
                    genres=c.get('genres')
                ),
                timeout=METADATA_LOOKUP_TIMEOUT_SECONDS
            )
        except Exception:
            # Keep the feed responsive if a metadata provider is unavailable.
            meta = {
                "poster_url": tmdb_service.get_clean_fallback_poster(
                    c['clean_title'], c.get('year'), c.get('genres')
                ),
                "overview": ""
            }
        c['poster_url'] = meta['poster_url']
        c['overview'] = meta.get('overview', '')
        return c

    return await asyncio.gather(*[_enrich_single(c) for c in cards])


@router.get("/feed")
async def get_recommendation_feed(
    genres: Optional[str] = Query(None, description="Comma-separated genres"),
    count: int = Query(20, ge=10, le=40),
    user: Optional[Dict[str, Any]] = Depends(get_current_user),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    """
    Primary recommendation feed — long-tail focused, naturally mixed.
    Returns a single list of movies with no algorithm labels.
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

    # Recommendation scoring uses synchronous NumPy/pandas work across the full
    # catalog. Run it in a worker thread so it doesn't block other API requests.
    recommendations = await run_in_threadpool(
        engine.get_long_tail_recommendations,
        user_genres,
        user_ratings,
        user_favs,
        user_watched,
        count
    )

    enriched = await enrich_cards(recommendations)

    return {
        "recommendations": enriched,
        "mixed_feed": enriched  # backward compat
    }


@router.get("/genre/{genre}")
async def get_by_genre(
    genre: str,
    top_k: int = Query(30, ge=4, le=60),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    results = engine.get_underrated_movies(genre=genre, min_quality=3.0, top_k=top_k)
    return await enrich_cards(results)


@router.get("/similar/{movie_id}")
async def get_similar(
    movie_id: int,
    top_k: int = Query(12, ge=4, le=30),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    results = engine.get_because_you_liked(movie_id=movie_id, top_k=top_k)
    return await enrich_cards(results)
