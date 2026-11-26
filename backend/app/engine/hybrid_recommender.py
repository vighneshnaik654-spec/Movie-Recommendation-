import os
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple

from app.engine.content_based import ContentBasedRecommender
from app.engine.collaborative import CollaborativeFilteringRecommender
from app.engine.reranker import PersonalizedReranker


class HybridMovieRecommender:
    """
    Two-Stage Hybrid Movie Recommendation Engine supporting:
    - Balanced 50/50 Distribution:
      1. Long-Tail Discoveries (50%): Lesser-known, underrated films with strong rating quality
      2. Highly Rated Movies (50%): Acclaimed cinematic achievements with strong community consensus
    - Zero technical jargon exposed to users
    """

    MOOD_MAPPINGS = {
        "thriller": ["Thriller", "Mystery", "Crime", "suspense", "twist ending", "dark"],
        "emotional": ["Drama", "Romance", "emotional", "touching", "sad", "tearjerker"],
        "feel-good": ["Comedy", "Animation", "Family", "Adventure", "uplifting", "feel good", "heartwarming"],
        "suspenseful": ["Mystery", "Thriller", "Horror", "psychological", "tension", "creepy"],
        "inspirational": ["Biography", "Drama", "inspirational", "motivational", "courage", "overcoming obstacles"],
        "dark": ["Film-Noir", "Crime", "Horror", "grim", "bleak", "cynical", "gritty"],
        "comedy": ["Comedy", "humor", "funny", "hilarious", "parody", "satire"],
        "mind-bending": ["Sci-Fi", "Mystery", "surreal", "philosophical", "mindfuck", "time travel", "existential"]
    }

    def __init__(self, data_processed_dir: str):
        self.data_dir = data_processed_dir
        self.catalog_path = os.path.join(data_processed_dir, "movies_catalog.pkl")
        self.cf_subset_path = os.path.join(data_processed_dir, "ratings_cf_subset.pkl")
        self.svd_model_path = os.path.join(data_processed_dir, "svd_model.joblib")

        print(f"Initializing HybridMovieRecommender from {self.catalog_path}...")
        self.movies_df = pd.read_pickle(self.catalog_path)

        # Index by movieId for O(1) lookups
        self.movies_by_id: Dict[int, Dict[str, Any]] = {}
        for _, row in self.movies_df.iterrows():
            m_dict = row.to_dict()
            self.movies_by_id[int(row['movieId'])] = m_dict

        # Initialize Content-Based engine
        self.content_engine = ContentBasedRecommender(self.movies_df)

        # Initialize Collaborative Filtering engine
        ratings_df = None
        if not os.path.exists(self.svd_model_path) and os.path.exists(self.cf_subset_path):
            ratings_df = pd.read_pickle(self.cf_subset_path)

        self.cf_engine = CollaborativeFilteringRecommender(
            ratings_df=ratings_df,
            model_cache_path=self.svd_model_path,
            n_components=50
        )

        self.reranker = PersonalizedReranker(
            weight_quality=0.35,
            weight_preference=0.35,
            weight_discovery=0.20,
            weight_diversity=0.10,
            target_tail_ratio=0.50
        )

    def get_movie_by_id(self, movie_id: int) -> Optional[Dict[str, Any]]:
        return self.movies_by_id.get(movie_id)

    def search_movies(self, query: str, limit: int = 15) -> List[Dict[str, Any]]:
        q = str(query).strip().lower()
        if not q:
            return []

        matches = []
        for mid, m in self.movies_by_id.items():
            if q in str(m.get('clean_title', '')).lower() or q in str(m.get('title', '')).lower():
                matches.append(self._format_movie_card(m))
                if len(matches) >= limit:
                    break
        return matches

    def _format_movie_card(self, m: Dict[str, Any]) -> Dict[str, Any]:
        """
        Formats movie cards cleanly with audience ratings, release year, genres,
        and popularity, WITHOUT any technical algorithm badges.
        """
        return {
            "movieId": int(m['movieId']),
            "title": str(m['title']),
            "clean_title": str(m['clean_title']),
            "year": int(m['year']) if pd.notnull(m.get('year')) else None,
            "genres": m.get('genres_list', []),
            "avg_rating": float(m.get('avg_rating', 0.0)),
            "bayesian_rating": float(m.get('bayesian_rating', 0.0)),
            "rating_count": int(m.get('rating_count', 0)),
            "popularity_score": float(m.get('popularity_score', 0.0)),
            "is_underrated": bool(m.get('is_underrated', False))
        }

    def get_balanced_50_50_recommendations(
        self,
        user_genres: List[str],
        user_ratings: Dict[int, float],
        user_favourite_ids: List[int],
        user_watched_ids: List[int],
        target_count: int = 20
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Generates an exact 50:50 distribution:
        - 50% Long-Tail Discoveries (lesser-known, lower popularity, high quality)
        - 50% Highly Rated Movies (critically acclaimed audience favorites)
        Guarantees zero duplicates across both sets.
        """
        watched_set = set(user_watched_ids or [])
        watched_set.update(user_ratings.keys())

        # 1. Content preference scoring
        content_scores = self.content_engine.score_candidates_for_user_profile(
            preferred_genres=user_genres,
            liked_movie_ids=user_favourite_ids
        )

        # 2. Collaborative preference scoring
        all_movie_ids = self.movies_df['movieId'].tolist()
        cf_scores = self.cf_engine.score_candidates_for_user(
            user_ratings=user_ratings,
            liked_movie_ids=user_favourite_ids,
            all_movie_ids=all_movie_ids
        )

        half_target = target_count // 2
        tail_candidates = []
        high_rated_candidates = []

        for i, row in self.movies_df.iterrows():
            m_id = int(row['movieId'])
            if m_id in watched_set:
                continue

            b_rating = float(row.get('bayesian_rating', 0.0))
            if b_rating < 3.2:
                continue

            # Combined preference score
            pref = 0.55 * float(content_scores[i]) + 0.45 * float(cf_scores[i])
            genres = row.get('genres_list', [])
            overlap = sum(1 for g in genres if g in user_genres)
            if overlap > 0:
                pref += 0.12 * min(overlap, 3)

            cand = self._format_movie_card(row.to_dict())
            cand['pref_score'] = min(1.0, pref)

            cat = row.get('long_tail_category')
            pop = float(row.get('popularity_score', 0))

            # Group A: Long-Tail Candidates (lesser-known, lower popularity <= 45%, high quality)
            if (cat in ['LONG_TAIL', 'MID_TAIL'] or pop <= 45.0) and b_rating >= 3.35:
                # Ranking score prioritizes quality + relevance + rarity
                rank_score = 0.40 * (b_rating / 5.0) + 0.35 * cand['pref_score'] + 0.25 * ((100 - pop) / 100.0)
                cand['rank_score'] = rank_score
                cand['match_score'] = int(np.clip(rank_score * 100, 65, 98))
                cand['recommendation_reason'] = f"A lesser-known, highly rated film matching your interest in {', '.join(genres[:2])}."
                tail_candidates.append(cand)

            # Group B: Highly Rated Candidates (Bayesian rating >= 3.75, high community consensus)
            if b_rating >= 3.75:
                # Ranking score prioritizes high quality + user match
                rank_score = 0.55 * (b_rating / 5.0) + 0.45 * cand['pref_score']
                cand['rank_score'] = rank_score
                cand['match_score'] = int(np.clip(rank_score * 100, 70, 99))
                cand['recommendation_reason'] = f"Critically acclaimed with an outstanding {b_rating:.1f}/5.0 audience rating."
                high_rated_candidates.append(cand)

        # Sort each pool descending
        tail_candidates.sort(key=lambda x: x['rank_score'], reverse=True)
        high_rated_candidates.sort(key=lambda x: x['rank_score'], reverse=True)

        selected_tail: List[Dict[str, Any]] = []
        selected_high_rated: List[Dict[str, Any]] = []
        used_ids = set()

        # Select 10 long-tail movies
        for c in tail_candidates:
            if c['movieId'] not in used_ids:
                selected_tail.append(c)
                used_ids.add(c['movieId'])
                if len(selected_tail) >= half_target:
                    break

        # Select 10 highly-rated movies without duplication
        for c in high_rated_candidates:
            if c['movieId'] not in used_ids:
                selected_high_rated.append(c)
                used_ids.add(c['movieId'])
                if len(selected_high_rated) >= half_target:
                    break

        # Interleave 1:1 for balanced mixed feed (total 20)
        mixed_feed = []
        max_len = max(len(selected_tail), len(selected_high_rated))
        for idx in range(max_len):
            if idx < len(selected_tail):
                mixed_feed.append(selected_tail[idx])
            if idx < len(selected_high_rated):
                mixed_feed.append(selected_high_rated[idx])

        return {
            "long_tail_discoveries": selected_tail,
            "highly_rated_movies": selected_high_rated,
            "mixed_feed": mixed_feed
        }

    def get_underrated_movies(
        self,
        genre: Optional[str] = None,
        min_quality: float = 3.65,
        top_k: int = 15
    ) -> List[Dict[str, Any]]:
        filtered = self.movies_df[
            (self.movies_df['is_underrated'] == True) &
            (self.movies_df['bayesian_rating'] >= min_quality)
        ]

        if genre:
            filtered = filtered[filtered['genres_list'].apply(lambda gl: genre in gl)]

        sorted_df = filtered.sort_values(by=['discovery_score', 'bayesian_rating'], ascending=[False, False])

        results = []
        for _, row in sorted_df.head(top_k).iterrows():
            card = self._format_movie_card(row.to_dict())
            card['match_score'] = int(np.clip(card.get('discovery_score', 80), 75, 96))
            card['recommendation_reason'] = f"A high-quality, lesser-known title ({card['bayesian_rating']:.1f}/5.0) overlooked by mainstream viewers."
            results.append(card)
        return results

    def get_because_you_liked(self, movie_id: int, top_k: int = 12) -> List[Dict[str, Any]]:
        sims = self.content_engine.get_similar_movies(
            movie_id=movie_id,
            top_k=top_k,
            long_tail_only=False,
            min_bayesian_rating=3.2
        )
        # Format cleanly without badges
        return [self._format_movie_card(s) for s in sims]

    def get_hidden_gems_by_mood(self, mood: str, top_k: int = 15) -> List[Dict[str, Any]]:
        mood_key = mood.lower().strip()
        tokens = self.MOOD_MAPPINGS.get(mood_key, [mood_key])

        matching = []
        for mid, m in self.movies_by_id.items():
            if m.get('bayesian_rating', 0.0) < 3.4:
                continue

            genres = [g.lower() for g in m.get('genres_list', [])]
            tags = str(m.get('tags_string', '')).lower()

            match_count = sum(1 for t in tokens if (t.lower() in genres or t.lower() in tags))
            if match_count > 0:
                card = self._format_movie_card(m)
                card['match_count'] = match_count
                matching.append(card)

        matching.sort(key=lambda x: (x['match_count'] * 20 + x['bayesian_rating'] * 10), reverse=True)

        results = []
        for c in matching[:top_k]:
            c['match_score'] = int(np.clip(c['bayesian_rating'] * 19, 72, 97))
            c['recommendation_reason'] = f"Curated title matching your selected mood."
            results.append(c)
        return results
