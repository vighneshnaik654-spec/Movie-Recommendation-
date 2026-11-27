import asyncio
from typing import List, Optional
from fastapi import APIRouter, Query, HTTPException, Depends

from app.services.tmdb_service import tmdb_service
from app.config import settings
from app.engine.hybrid_recommender import HybridMovieRecommender

router = APIRouter(prefix="/movies", tags=["Movies & Metadata"])


async def _enrich_movies(items: list) -> list:
    async def _one(m):
        meta = await tmdb_service.fetch_movie_metadata(m['movieId'], m['clean_title'], m.get('year'), m.get('genres'))
        m['poster_url'] = meta['poster_url']
        m['overview'] = meta.get('overview', '')
        return m
    return await asyncio.gather(*[_one(m) for m in items])

# Global recommender instance initialized once on startup
_recommender_instance: Optional[HybridMovieRecommender] = None

def get_recommender() -> HybridMovieRecommender:
    global _recommender_instance
    if _recommender_instance is None:
        _recommender_instance = HybridMovieRecommender(settings.DATA_PROCESSED_DIR)
    return _recommender_instance


@router.get("/genres")
def get_genres(engine: HybridMovieRecommender = Depends(get_recommender)):
    """Returns all genres with movie counts."""
    return engine.get_all_genres_with_counts()


@router.get("/moods")
def get_moods():
    return [
        {"id": "thriller", "label": "Psychological & Thriller", "desc": "Gripping, tense, unpredictable narratives", "icon": "Flame"},
        {"id": "emotional", "label": "Emotional & Touching", "desc": "Deeply resonant, tearjerkers, human struggles", "icon": "Heart"},
        {"id": "feel-good", "label": "Feel-Good & Uplifting", "desc": "Joyful, heartwarming comedies", "icon": "Smile"},
        {"id": "suspenseful", "label": "Suspenseful & Eerie", "desc": "Atmospheric, edge-of-your-seat mystery", "icon": "Eye"},
        {"id": "inspirational", "label": "Inspirational & True Stories", "desc": "Courage, triumph, and personal growth", "icon": "Sparkles"},
        {"id": "dark", "label": "Dark, Gritty & Noir", "desc": "Cynical, neo-noir, morally grey journeys", "icon": "Moon"},
        {"id": "comedy", "label": "Sharp & Satirical Comedy", "desc": "Witty satire, absurdism, indie humour", "icon": "Laugh"},
        {"id": "mind-bending", "label": "Mind-Bending Sci-Fi", "desc": "Surreal, philosophical, reality-questioning", "icon": "Compass"}
    ]


@router.get("/search")
async def search_movies(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=50),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    results = engine.search_movies(q, limit=limit)
    # Enrich with posters concurrently
    return await _enrich_movies(results)


@router.get("/browse")
async def browse_catalog(
    genre: Optional[str] = Query(None),
    min_rating: float = Query(0.0, ge=0, le=5),
    min_year: Optional[int] = Query(None),
    max_year: Optional[int] = Query(None),
    sort: str = Query("recommended"),
    page: int = Query(1, ge=1),
    page_size: int = Query(40, ge=10, le=100),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    """
    Browse the full 27K+ movie catalog with filters, sorting, and pagination.
    """
    result = engine.browse_catalog(
        genre=genre,
        min_rating=min_rating,
        min_year=min_year,
        max_year=max_year,
        sort_by=sort,
        page=page,
        page_size=page_size
    )
    # Enrich movies with posters concurrently
    result["movies"] = await _enrich_movies(result["movies"])
    return result


@router.get("/genre/{genre}")
async def get_genre_movies(
    genre: str,
    sort: str = Query("recommended"),
    min_rating: float = Query(0.0, ge=0, le=5),
    page: int = Query(1, ge=1),
    page_size: int = Query(40, ge=10, le=100),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    """
    Browse all movies in a specific genre with filters, sorting, and pagination.
    """
    result = engine.get_movies_by_genre(
        genre=genre,
        sort_by=sort,
        min_rating=min_rating,
        page=page,
        page_size=page_size
    )
    # Enrich with posters concurrently
    result["movies"] = await _enrich_movies(result["movies"])
    return result


@router.get("/stats")
def get_catalog_stats(engine: HybridMovieRecommender = Depends(get_recommender)):
    """Returns catalog statistics."""
    return {
        "total_movies": engine.total_movies,
        "total_genres": len(engine.genre_index),
        "popularity_thresholds": {
            "p25": engine.p25,
            "p50": engine.p50,
            "p75": engine.p75,
            "p90": engine.p90
        }
    }


@router.get("/{movie_id}")
async def get_movie_details(
    movie_id: int,
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    movie = engine.get_movie_by_id(movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found in catalog.")

    formatted = engine._format_movie_card(movie)
    meta = await tmdb_service.fetch_movie_metadata(movie_id, formatted['clean_title'], formatted['year'], formatted['genres'])

    formatted['poster_url'] = meta['poster_url']
    formatted['backdrop_url'] = meta.get('backdrop_url')
    formatted['overview'] = meta['overview']
    formatted['tags'] = [t for t in str(movie.get('tags_string', '')).split() if t][:15]

    # Related movies
    similar = engine.get_because_you_liked(movie_id, top_k=6)
    for s in similar:
        s_meta = await tmdb_service.fetch_movie_metadata(s['movieId'], s['clean_title'], s['year'], s['genres'])
        s['poster_url'] = s_meta['poster_url']
    formatted['similar_hidden_gems'] = similar

    return formatted
