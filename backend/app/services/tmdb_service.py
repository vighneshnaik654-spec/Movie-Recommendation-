import os
import re
import sqlite3
import urllib.parse
import asyncio
from typing import Optional, Dict, Any, List
import httpx
import pandas as pd
from app.config import settings

CACHE_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "poster_cache.db")


def _normalize_title(title: str) -> str:
    """
    Normalizes MovieLens titles:
    - Strips parenthetical foreign/alt titles e.g. 'Gladiators, The (Gladiatorerna)' -> 'Gladiators, The'
    - Moves trailing articles ', The', ', A', ', An' to the front -> 'The Gladiators'
    """
    no_paren = re.sub(r'\s*\([^)]*\)', '', str(title)).strip()
    for art in (", The", ", A", ", An"):
        if no_paren.endswith(art):
            no_paren = f"{art[2:]} {no_paren[:-len(art)].strip()}"
            break
    return no_paren


def _title_matches(query_title: str, candidate_title: str) -> bool:
    """
    Verifies that a Wikipedia search result title actually corresponds to the movie
    to prevent assigning an unrelated film's poster.
    """
    q_clean = re.sub(r'[^a-z0-9\s]', '', query_title.lower()).strip()
    c_clean = re.sub(r'\([^)]*\)', '', candidate_title.lower())
    c_clean = re.sub(r'[^a-z0-9\s]', '', c_clean).strip()
    if not q_clean or not c_clean:
        return False
    if q_clean == c_clean or q_clean in c_clean or c_clean in q_clean:
        return True
    q_words = [w for w in q_clean.split() if len(w) > 2]
    c_words = set(c_clean.split())
    if not q_words:
        return False
    overlap = sum(1 for w in q_words if w in c_words)
    return (overlap / len(q_words)) >= 0.8


class PosterService:
    """
    Retrieves authentic movie posters and metadata.
    Sources (in priority order):
    1. In-memory cache
    2. SQLite cache (poster_cache.db)
    3. TMDB API via links.csv movieId -> tmdbId mapping (when TMDB_API_KEY is set)
    4. TMDB API via title search (when TMDB_API_KEY is set)
    5. Wikipedia REST summary + verified Wikipedia search (handles normalized titles & fair-use posters)
    6. Clean dark charcoal SVG fallback with movie title (never random/unrelated posters)
    """

    def __init__(self, tmdb_api_key: Optional[str] = None):
        self.tmdb_api_key = tmdb_api_key or settings.TMDB_API_KEY
        self.memory_cache: Dict[int, Dict[str, Any]] = {}
        self.tmdb_id_map: Dict[int, int] = {}
        self._wiki_sem = asyncio.Semaphore(8)
        self._init_sqlite_cache()
        self._load_links_csv()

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

    def _load_links_csv(self):
        links_path = os.path.join(settings.DATA_RAW_DIR, "links.csv")
        if os.path.exists(links_path):
            try:
                df = pd.read_csv(links_path)
                for _, row in df.iterrows():
                    mid = int(row['movieId'])
                    tmdb = row.get('tmdbId')
                    if pd.notnull(tmdb):
                        self.tmdb_id_map[mid] = int(tmdb)
                print(f"Loaded {len(self.tmdb_id_map)} TMDB ID mappings from links.csv")
            except Exception as e:
                print(f"Warning: Could not load links.csv: {e}")

    def _get_from_db(self, movie_id: int) -> Optional[Dict[str, Any]]:
        try:
            conn = sqlite3.connect(CACHE_DB_PATH)
            cur = conn.cursor()
            cur.execute("SELECT poster_url, backdrop_url, overview FROM movie_posters WHERE movie_id = ?", (movie_id,))
            row = cur.fetchone()
            conn.close()
            if row and row[0] and row[0].startswith("http"):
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
        year_str = f"({year})" if year else ""
        display_title = (clean_title[:28] + "...") if len(clean_title) > 30 else clean_title
        display_title = display_title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&apos;").replace('"', "&quot;")

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 750" width="100%" height="100%">
          <defs>
            <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#1a1a1a"/>
              <stop offset="100%" stop-color="#111111"/>
            </linearGradient>
          </defs>
          <rect width="500" height="750" fill="url(#bg)"/>
          <rect x="20" y="20" width="460" height="710" rx="4" fill="none" stroke="#2a2a2a" stroke-width="1"/>
          <text x="250" y="370" font-family="system-ui, -apple-system, sans-serif" font-size="22" font-weight="700" fill="#E5E5E5" text-anchor="middle">{display_title}</text>
          <text x="250" y="405" font-family="system-ui, -apple-system, sans-serif" font-size="16" fill="#888888" text-anchor="middle">{year_str}</text>
        </svg>"""
        encoded = urllib.parse.quote(svg)
        return f"data:image/svg+xml;utf8,{encoded}"

    async def _fetch_tmdb_by_id(self, tmdb_id: int) -> Optional[Dict[str, Any]]:
        if not self.tmdb_api_key:
            return None
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                url = f"https://api.themoviedb.org/3/movie/{tmdb_id}"
                res = await client.get(url, params={"api_key": self.tmdb_api_key})
                if res.status_code == 200:
                    data = res.json()
                    if data.get("poster_path"):
                        return {
                            "poster_url": f"https://image.tmdb.org/t/p/w500{data['poster_path']}",
                            "backdrop_url": f"https://image.tmdb.org/t/p/w1280{data['backdrop_path']}" if data.get("backdrop_path") else None,
                            "overview": data.get("overview")
                        }
        except Exception:
            pass
        return None

    async def _fetch_tmdb_by_search(self, clean_title: str, year: Optional[int] = None) -> Optional[Dict[str, Any]]:
        if not self.tmdb_api_key:
            return None
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                params = {"api_key": self.tmdb_api_key, "query": clean_title}
                if year:
                    params["year"] = str(year)
                res = await client.get("https://api.themoviedb.org/3/search/movie", params=params)
                if res.status_code == 200:
                    results = res.json().get("results", [])
                    if results and results[0].get("poster_path"):
                        top = results[0]
                        return {
                            "poster_url": f"https://image.tmdb.org/t/p/w500{top['poster_path']}",
                            "backdrop_url": f"https://image.tmdb.org/t/p/w1280{top['backdrop_path']}" if top.get("backdrop_path") else None,
                            "overview": top.get("overview")
                        }
        except Exception:
            pass
        return None

    async def _wiki_summary(self, client: httpx.AsyncClient, slug: str, headers: dict) -> Optional[Dict[str, Any]]:
        try:
            encoded_slug = urllib.parse.quote(slug.replace(" ", "_"))
            wiki_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded_slug}"
            res = await client.get(wiki_url, headers=headers)
            if res.status_code == 200:
                data = res.json()
                thumb = data.get("thumbnail", {}).get("source")
                if thumb and "upload.wikimedia.org" in thumb:
                    return {
                        "poster_url": thumb,
                        "overview": data.get("extract")
                    }
        except Exception:
            pass
        return None

    async def _fetch_wikipedia_poster(self, clean_title: str, year: Optional[int] = None) -> Optional[Dict[str, Any]]:
        norm_title = _normalize_title(clean_title)
        titles_to_try = [norm_title]
        if clean_title != norm_title:
            titles_to_try.append(clean_title)

        slug_candidates: List[str] = []
        for t in titles_to_try:
            if year:
                slug_candidates.append(f"{t} ({year} film)")
            slug_candidates.append(f"{t} (film)")
            slug_candidates.append(t)

        headers = {"User-Agent": "CineTailDiscovery/1.0 (contact@cinetail.local)"}

        async with self._wiki_sem:
            async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
                # 1. Direct REST summary lookup
                for slug in slug_candidates:
                    hit = await self._wiki_summary(client, slug, headers)
                    if hit:
                        return hit

                # 2. Verified Wikipedia search -> REST summary
                try:
                    q = f'"{norm_title}" {year} film' if year else f'"{norm_title}" film'
                    search_url = "https://en.wikipedia.org/w/api.php"
                    res = await client.get(
                        search_url,
                        params={"action": "query", "list": "search", "srsearch": q, "srlimit": 5, "format": "json"},
                        headers=headers
                    )
                    if res.status_code == 200:
                        items = res.json().get("query", {}).get("search", [])
                        for item in items:
                            page_title = item.get("title", "")
                            if _title_matches(norm_title, page_title):
                                hit = await self._wiki_summary(client, page_title, headers)
                                if hit:
                                    return hit
                except Exception:
                    pass
        return None

    async def fetch_movie_metadata(
        self,
        movie_id: int,
        clean_title: str,
        year: Optional[int] = None,
        genres: Optional[list] = None
    ) -> Dict[str, Any]:
        if movie_id in self.memory_cache:
            return self.memory_cache[movie_id]

        db_cached = self._get_from_db(movie_id)
        if db_cached:
            self.memory_cache[movie_id] = db_cached
            return db_cached

        fallback_poster = self.get_clean_fallback_poster(clean_title, year, genres)
        genre_desc = ", ".join(genres or ['film'])
        default_overview = f"A notable work in {genre_desc}."

        norm_title = _normalize_title(clean_title)
        found = None

        # 1. TMDB by direct ID (links.csv)
        tmdb_id = self.tmdb_id_map.get(movie_id)
        if tmdb_id:
            found = await self._fetch_tmdb_by_id(tmdb_id)

        # 2. TMDB by title search
        if not found:
            found = await self._fetch_tmdb_by_search(norm_title, year)

        # 3. Wikipedia (normalized slugs + verified search)
        if not found:
            found = await self._fetch_wikipedia_poster(clean_title, year)

        final_poster = (found or {}).get("poster_url", fallback_poster)
        final_backdrop = (found or {}).get("backdrop_url")
        final_overview = (found or {}).get("overview") or default_overview

        meta = {
            "poster_url": final_poster,
            "backdrop_url": final_backdrop,
            "overview": final_overview
        }

        # Only persist real HTTP URLs in SQLite so future lookups can retry if needed
        if final_poster.startswith("http"):
            self._save_to_db(movie_id, final_poster, final_backdrop, final_overview)
        self.memory_cache[movie_id] = meta
        return meta


tmdb_service = PosterService()
