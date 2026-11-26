import os
import sqlite3
import urllib.parse
import urllib.request
import json
import asyncio
from typing import Optional, Dict, Any, List
import httpx
from app.config import settings

CACHE_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "poster_cache.db")


class PosterService:
    """
    Retrieves authentic movie posters and metadata.
    Primary sources:
    1. Persistent SQLite Cache (instant 0ms response for previously fetched films)
    2. Wikipedia / Wikimedia REST API (official high-res theatrical posters for thousands of films)
    3. TMDB API (when API key is provided)
    4. Clean, understated cinematic portrait fallback card (NO oversized play icons).
    """

    def __init__(self, tmdb_api_key: Optional[str] = None):
        self.tmdb_api_key = tmdb_api_key or settings.TMDB_API_KEY
        self.memory_cache: Dict[int, Dict[str, Any]] = {}
        self._init_sqlite_cache()

    def _init_sqlite_cache(self):
        os.makedirs(os.path.dirname(CACHE_DB_PATH), exist_ok=True)
        conn = sqlite3.connect(CACHE_DB_PATH)
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS movie_posters (
                    movie_id INTEGER PRIMARY KEY,
                    poster_url TEXT NOT NULL,
                    backdrop_url TEXT,
                    overview TEXT
                )
            """)
        conn.close()

    def _get_from_db(self, movie_id: int) -> Optional[Dict[str, Any]]:
        try:
            conn = sqlite3.connect(CACHE_DB_PATH)
            cur = conn.cursor()
            cur.execute("SELECT poster_url, backdrop_url, overview FROM movie_posters WHERE movie_id = ?", (movie_id,))
            row = cur.fetchone()
            conn.close()
            if row:
                return {
                    "poster_url": row[0],
                    "backdrop_url": row[1],
                    "overview": row[2]
                }
        except Exception:
            pass
        return None

    def _save_to_db(self, movie_id: int, poster_url: str, backdrop_url: Optional[str], overview: Optional[str]):
        try:
            conn = sqlite3.connect(CACHE_DB_PATH)
            with conn:
                conn.execute("""
                    INSERT OR REPLACE INTO movie_posters (movie_id, poster_url, backdrop_url, overview)
                    VALUES (?, ?, ?, ?)
                """, (movie_id, poster_url, backdrop_url, overview or ""))
            conn.close()
        except Exception:
            pass

    def get_clean_fallback_poster(self, clean_title: str, year: Optional[int] = None, genres: Optional[list] = None) -> str:
        """
        Creates an understated, elegant dark charcoal fallback card with title and release year.
        No giant play icons or bright gradients.
        """
        year_str = f"({year})" if year else ""
        genre_str = " • ".join((genres or [])[:2]).upper() if genres else "CINEMA"
        display_title = (clean_title[:30] + "...") if len(clean_title) > 32 else clean_title

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 750" width="100%" height="100%">
          <rect width="500" height="750" fill="#1C1C1C" />
          <rect x="25" y="25" width="450" height="700" fill="none" stroke="#2D2D2D" stroke-width="2" />
          <line x1="60" y1="520" x2="440" y2="520" stroke="#3D3D3D" stroke-width="1" />
          <text x="250" y="380" font-family="'Cinzel', Georgia, serif" font-size="48" font-weight="bold" fill="#3A3A3A" text-anchor="middle">FILM</text>
          <text x="250" y="565" font-family="system-ui, -apple-system, sans-serif" font-size="24" font-weight="700" fill="#F5F5F5" text-anchor="middle">{display_title}</text>
          <text x="250" y="605" font-family="system-ui, -apple-system, sans-serif" font-size="18" fill="#888888" text-anchor="middle">{year_str}</text>
          <text x="250" y="650" font-family="system-ui, -apple-system, sans-serif" font-size="14" font-weight="600" fill="#D4A373" text-anchor="middle" letter-spacing="2">{genre_str}</text>
        </svg>"""
        
        encoded = urllib.parse.quote(svg)
        return f"data:image/svg+xml;utf8,{encoded}"

    async def fetch_movie_metadata(
        self,
        movie_id: int,
        clean_title: str,
        year: Optional[int] = None,
        genres: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Fetches official poster image. Checks in-memory cache, then SQLite cache,
        then queries Wikipedia/Wikimedia REST API and TMDB API.
        """
        if movie_id in self.memory_cache:
            return self.memory_cache[movie_id]

        db_cached = self._get_from_db(movie_id)
        if db_cached:
            self.memory_cache[movie_id] = db_cached
            return db_cached

        fallback_poster = self.get_clean_fallback_poster(clean_title, year, genres)
        genre_desc = ", ".join(genres or ['film'])
        default_overview = f"A notable work in {genre_desc}, appreciated by cinema audiences for its thematic direction."

        found_poster = None
        found_backdrop = None
        found_overview = default_overview

        # 1. Try TMDB if key configured
        if self.tmdb_api_key:
            try:
                async with httpx.AsyncClient(timeout=3.5) as client:
                    q_params = {"api_key": self.tmdb_api_key, "query": clean_title}
                    if year:
                        q_params["year"] = str(year)
                    res = await client.get("https://api.themoviedb.org/3/search/movie", params=q_params)
                    if res.status_code == 200:
                        results = res.json().get("results", [])
                        if results:
                            top = results[0]
                            if top.get("poster_path"):
                                found_poster = f"https://image.tmdb.org/t/p/w500{top['poster_path']}"
                            if top.get("backdrop_path"):
                                found_backdrop = f"https://image.tmdb.org/t/p/w1280{top['backdrop_path']}"
                            if top.get("overview"):
                                found_overview = top["overview"]
            except Exception:
                pass

        # 2. If no TMDB poster, resolve real theatrical poster from Wikipedia/Wikimedia Commons
        if not found_poster:
            slug_candidates = [
                f"{clean_title} (film)",
                f"{clean_title} ({year} film)" if year else None,
                clean_title
            ]
            async with httpx.AsyncClient(timeout=3.0) as client:
                headers = {"User-Agent": "CineTailDiscovery/1.0 (contact@cinetail.local)"}
                for slug in slug_candidates:
                    if not slug:
                        continue
                    try:
                        encoded_slug = urllib.parse.quote(slug.replace(" ", "_"))
                        wiki_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded_slug}"
                        res = await client.get(wiki_url, headers=headers)
                        if res.status_code == 200:
                            data = res.json()
                            thumb = data.get("thumbnail", {}).get("source")
                            if thumb and ("upload.wikimedia.org" in thumb):
                                found_poster = thumb
                                if data.get("extract"):
                                    found_overview = data["extract"]
                                break
                    except Exception:
                        pass

        final_poster = found_poster or fallback_poster
        meta = {
            "poster_url": final_poster,
            "backdrop_url": found_backdrop,
            "overview": found_overview
        }

        # Cache in SQLite and memory
        self._save_to_db(movie_id, final_poster, found_backdrop, found_overview)
        self.memory_cache[movie_id] = meta
        return meta


tmdb_service = PosterService()
