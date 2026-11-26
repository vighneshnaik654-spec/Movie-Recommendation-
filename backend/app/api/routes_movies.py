from typing import List, Optional
from fastapi import APIRouter, Query, HTTPException, Depends

from app.services.tmdb_service import tmdb_service
from app.config import settings
from app.engine.hybrid_recommender import HybridMovieRecommender

router = APIRouter(prefix="/movies", tags=["Movies & Metadata"])

# Global recommender instance initialized once on startup
_recommender_instance: Optional[HybridMovieRecommender] = None

def get_recommender() -> HybridMovieRecommender:
    global _recommender_instance
    if _recommender_instance is None:
        _recommender_instance = HybridMovieRecommender(settings.DATA_PROCESSED_DIR)
    return _recommender_instance


@router.get("/genres")
def get_genres(engine: HybridMovieRecommender = Depends(get_recommender)):
    # Standard MovieLens genres
    genres = [
        "Action", "Adventure", "Animation", "Children", "Comedy", "Crime",
        "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror", "IMAX",
        "Musical", "Mystery", "Romance", "Sci-Fi", "Thriller", "War", "Western"
    ]
    return genres


@router.get("/moods")
def get_moods():
    return [
        {"id": "thriller", "label": "Psychological & Thriller", "desc": "Gripping, tense, unpredictable narratives", "icon": "Flame"},
        {"id": "emotional", "label": "Emotional & Touching", "desc": "Deeply resonant, tearjerkers, human struggles", "icon": "Heart"},
        {"id": "feel-good", "label": "Feel-Good & Uplifting", "desc": "Joyful, heartwarming, heartwarming comedies", "icon": "Smile"},
        {"id": "suspenseful", "label": "Suspenseful & Eerie", "desc": "Atmospheric, edge-of-your-seat mystery", "icon": "Eye"},
        {"id": "inspirational", "label": "Inspirational & True Stories", "desc": "Courage, triumph, and personal growth", "icon": "Sparkles"},
        {"id": "dark", "label": "Dark, Gritty & Noir", "desc": "Cynical, neo-noir, morally grey journeys", "icon": "Moon"},
        {"id": "comedy", "label": "Sharp & Satirical Comedy", "desc": "Witty satire, absurdism, indie humour", "icon": "Laugh"},
        {"id": "mind-bending", "label": "Mind-Bending Sci-Fi", "desc": "Surreal, philosophical, reality-questioning", "icon": "Compass"}
    ]


@router.get("/search")
async def search_movies(
    q: str = Query(..., min_length=1),
    limit: int = Query(15, ge=1, le=50),
    engine: HybridMovieRecommender = Depends(get_recommender)
):
    results = engine.search_movies(q, limit=limit)
    # Enrich with posters
    for r in results:
        meta = await tmdb_service.fetch_movie_metadata(r['movieId'], r['clean_title'], r['year'], r['genres'])
        r['poster_url'] = meta['poster_url']
        r['overview'] = meta['overview']
    return results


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
    formatted['backdrop_url'] = meta['backdrop_url']
    formatted['overview'] = meta['overview']
    formatted['tags'] = [t for t in str(movie.get('tags_string', '')).split() if t][:15]

    # Include related lesser-known movies
    similar_gems = engine.get_because_you_liked(movie_id, top_k=6)
    for s in similar_gems:
        s_meta = await tmdb_service.fetch_movie_metadata(s['movieId'], s['clean_title'], s['year'], s['genres'])
        s['poster_url'] = s_meta['poster_url']
    formatted['similar_hidden_gems'] = similar_gems

    return formatted
