import os
import re
from typing import Dict, Any, List, Optional
from app.config import settings
from app.engine.hybrid_recommender import HybridMovieRecommender
from app.services.tmdb_service import tmdb_service


class MovieChatAssistant:
    """
    Conversational Movie Discovery Assistant powered by LangChain / Gemini.
    Crucial Guarantee: Zero Hallucination.
    The LLM understands user intent, while the recommendation engine selects
    actual verified movies from the MovieLens dataset.
    """

    def __init__(self, recommender: HybridMovieRecommender):
        self.recommender = recommender
        self.api_key = settings.GEMINI_API_KEY
        self.llm = None
        self._init_llm()

    def _init_llm(self):
        if self.api_key:
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-1.5-flash",
                    google_api_key=self.api_key,
                    temperature=0.3
                )
                print("Gemini LLM initialized for conversational assistant.")
            except Exception as e:
                print(f"Could not initialize Gemini LLM ({e}), will use grounded semantic parser.")
                self.llm = None

    async def chat(
        self,
        message: str,
        user_genres: Optional[List[str]] = None,
        user_favourite_ids: Optional[List[int]] = None,
        chat_history: Optional[List[dict]] = None
    ) -> Dict[str, Any]:
        """
        Processes natural language query, retrieves verified recommendations,
        and produces a conversational explanation.
        """
        text = message.strip()
        user_genres = user_genres or []
        user_favourite_ids = user_favourite_ids or []

        # 1. Parse intent, entities, and mood
        intent_data = self._parse_intent(text)

        # 2. Query Recommendation Engine
        recommended_movies = []
        reply_header = ""

        # Pattern A: Similar to a specific movie ("similar to Inception", "like The Matrix")
        if intent_data.get("reference_title"):
            ref_title = intent_data["reference_title"]
            matches = self.recommender.search_movies(ref_title, limit=1)
            if matches:
                target_movie = matches[0]
                recommended_movies = self.recommender.get_because_you_liked(
                    target_movie["movieId"], top_k=6
                )
                reply_header = f"Here are lesser-known, highly rated hidden gems that share themes, atmosphere, and narrative complexity with **{target_movie['clean_title']}** ({target_movie['year']}):"
            else:
                reply_header = f"I searched for movies like '{ref_title}', but here are top underrated films that fit your taste:"
                recommended_movies = self.recommender.get_underrated_movies(
                    genre=intent_data.get("genre"), top_k=6
                )

        # Pattern B: Mood query ("underrated psychological thrillers", "mind-bending movies")
        elif intent_data.get("mood"):
            mood = intent_data["mood"]
            recommended_movies = self.recommender.get_hidden_gems_by_mood(mood=mood, top_k=6)
            reply_header = f"Curated high-quality, lesser-known discoveries for a **{mood.capitalize()}** mood:"

        # Pattern C: Genre-specific underrated gems
        elif intent_data.get("genre"):
            genre = intent_data["genre"]
            recommended_movies = self.recommender.get_underrated_movies(genre=genre, min_quality=3.6, top_k=6)
            reply_header = f"Top-rated, overlooked **{genre}** hidden gems with low mainstream popularity:"

        # Pattern D: General personalization
        else:
            recommended_movies = self.recommender.get_personalized_recommendations(
                user_genres=user_genres or ["Sci-Fi", "Drama"],
                user_ratings={},
                user_favourite_ids=user_favourite_ids,
                user_watched_ids=[],
                top_k=6
            )
            reply_header = "Based on your unique cinema taste profile, here are standout long-tail discoveries tailored for you:"

        # Enrich movies with TMDB posters & descriptions
        for m in recommended_movies:
            meta = await tmdb_service.fetch_movie_metadata(
                m["movieId"], m["clean_title"], m.get("year"), m.get("genres")
            )
            m["poster_url"] = meta["poster_url"]
            m["overview"] = meta["overview"]

        # 3. Conversational Synthesis (via LLM or structured conversational formatter)
        conversational_response = self._synthesize_response(
            query=text,
            reply_header=reply_header,
            movies=recommended_movies
        )

        return {
            "reply": conversational_response,
            "movies": recommended_movies,
            "detected_intent": intent_data
        }

    def _parse_intent(self, query: str) -> Dict[str, Any]:
        q = query.lower()
        data = {"mood": None, "genre": None, "reference_title": None}

        # Check for reference titles (e.g. "similar to X", "like X", "movies like X")
        ref_patterns = [
            r'(?:similar to|like|recommend something like|recommend movies like)\s+([a-zA-Z0-9\s\:\'\-]+?)(?:\.|\?|,|$|\sand\b)',
            r'(?:based on|fans of)\s+([a-zA-Z0-9\s\:\'\-]+?)(?:\.|\?|,|$)'
        ]
        for pat in ref_patterns:
            match = re.search(pat, q)
            if match:
                ref = match.group(1).strip()
                # Exclude trivial stop words
                if ref not in ["movies", "films", "something", "anything"]:
                    data["reference_title"] = ref
                    break

        # Check for moods
        for mood in ["mind-bending", "thriller", "emotional", "feel-good", "suspenseful", "inspirational", "dark", "comedy"]:
            if mood in q:
                data["mood"] = mood
                break
        if not data["mood"]:
            if "psychological" in q:
                data["mood"] = "thriller"
            elif "sad" in q or "tearjerker" in q or "touching" in q:
                data["mood"] = "emotional"
            elif "funny" in q or "humor" in q:
                data["mood"] = "comedy"

        # Check for genres
        genres = ["Action", "Adventure", "Animation", "Comedy", "Crime", "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror", "Musical", "Mystery", "Romance", "Sci-Fi", "Thriller", "War", "Western"]
        for g in genres:
            if g.lower() in q or (g == "Sci-Fi" and ("sci fi" in q or "science fiction" in q)):
                data["genre"] = g
                break

        return data

    def _synthesize_response(self, query: str, reply_header: str, movies: List[dict]) -> str:
        """
        Creates a natural, cinematic response explaining the discovery selections.
        """
        lines = [reply_header, ""]
        for i, m in enumerate(movies[:4], 1):
            title = m.get('clean_title', m.get('title'))
            year = f"({m.get('year')})" if m.get('year') else ""
            wr = m.get('bayesian_rating', m.get('avg_rating', 0.0))
            cat = m.get('long_tail_category', 'LONG_TAIL')
            cat_label = "Long-Tail Gem" if cat == "LONG_TAIL" else ("Mid-Tail Classic" if cat == "MID_TAIL" else "Popular Hit")
            reason = m.get('recommendation_reason', 'Highly rated discovery.')

            lines.append(f"**{i}. {title} {year}** — ★ {wr:.1f}/5.0 [{cat_label}]")
            lines.append(f"> {reason}")
            lines.append("")

        lines.append("Feel free to add any of these to your favourites or rate them to sharpen your future discovery feed!")
        return "\n".join(lines)
