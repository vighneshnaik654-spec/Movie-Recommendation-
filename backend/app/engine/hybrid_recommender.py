import os
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple

from app.engine.content_based import ContentBasedRecommender
from app.engine.collaborative import CollaborativeFilteringRecommender
from app.engine.reranker import PersonalizedReranker


class HybridMovieRecommender:
    """
    Hybrid Movie Recommendation Engine centered on long-tail discovery.
    All 27K+ movies are browsable. Recommendations focus on long-tail discovery
    with a balanced mix of hidden gems and acclaimed films.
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

        # Build genre index for fast genre browsing
        self.genre_index: Dict[str, List[int]] = {}
        for mid, m in self.movies_by_id.items():
            for g in m.get('genres_list', []):
                if g not in self.genre_index:
                    self.genre_index[g] = []
                self.genre_index[g].append(mid)

        # Build Indian cinema virtual category from tags and well-known Indian film titles
        indian_tag_pattern = r'\b(bollywood|hindi|tamil|telugu|malayalam|bengali|marathi|punjabi|kannada|satyajit ray|mani ratnam|aamir khan|shah rukh khan|salman khan|hrithik roshan|anurag kashyap|indian cinema|indian film|india)\b'
        indian_title_pattern = r'\b(lagaan|sholay|dilwale|dangal|3 idiots|swades|rang de basanti|taare zameen|pather panchali|aparajito|apur sansar|charulata|jalsaghar|slumdog millionaire|monsoon wedding|salaam bombay|gandhi|barfi|andhadhun|baahubali|bahubali|drishyam|kahaani|tumbbad|udaan|masaan|gangs of wasseypur|devdas|kabhi khushi|kal ho naa ho|chak de|zindagi na milegi|rockstar|haider|omkara|maqbool|black friday|satya)\b'
        indian_mask = (
            self.movies_df['tags_string'].fillna('').str.lower().str.contains(indian_tag_pattern, regex=True) |
            self.movies_df['clean_title'].fillna('').str.lower().str.contains(indian_title_pattern, regex=True)
        )
        # Exclude false positives like Indiana Jones
        indian_mask = indian_mask & (~self.movies_df['clean_title'].fillna('').str.lower().str.contains('indiana', regex=False))
        self.indian_movie_ids = set(self.movies_df[indian_mask]['movieId'].astype(int).tolist())
        self.genre_index["Indian"] = list(self.indian_movie_ids)
        print(f"Indexed {len(self.indian_movie_ids)} Indian cinema titles")

        # Compute popularity percentiles for proper classification
        rating_counts = self.movies_df['rating_count'].values
        self.p25 = float(np.percentile(rating_counts[rating_counts > 0], 25)) if len(rating_counts[rating_counts > 0]) > 0 else 1
        self.p50 = float(np.percentile(rating_counts[rating_counts > 0], 50)) if len(rating_counts[rating_counts > 0]) > 0 else 5
        self.p75 = float(np.percentile(rating_counts[rating_counts > 0], 75)) if len(rating_counts[rating_counts > 0]) > 0 else 50
        self.p90 = float(np.percentile(rating_counts[rating_counts > 0], 90)) if len(rating_counts[rating_counts > 0]) > 0 else 200
        print(f"Popularity thresholds: p25={self.p25}, p50={self.p50}, p75={self.p75}, p90={self.p90}")

        self.total_movies = len(self.movies_by_id)
        print(f"Total movies in catalog: {self.total_movies}")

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

    def search_movies(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        q = str(query).strip().lower()
        if not q:
            return []

        exact = []
        starts = []
        contains = []
        for mid, m in self.movies_by_id.items():
            ct = str(m.get('clean_title', '')).lower()
            t = str(m.get('title', '')).lower()
            if ct == q or t == q:
                exact.append(self._format_movie_card(m))
            elif ct.startswith(q) or t.startswith(q):
                starts.append(self._format_movie_card(m))
            elif q in ct or q in t:
                contains.append(self._format_movie_card(m))
            if len(exact) + len(starts) + len(contains) >= limit * 3:
                break

        # Sort each group by bayesian rating descending
        for lst in [exact, starts, contains]:
            lst.sort(key=lambda x: x.get('bayesian_rating', 0), reverse=True)

        result = exact + starts + contains
        return result[:limit]

    def _format_movie_card(self, m: Dict[str, Any]) -> Dict[str, Any]:
        """
        Formats movie cards cleanly — NO algorithm badges, NO classification labels.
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
        }

    # ----------------------------------------------------------------
    # BROWSE: Full catalog access (20K+ movies)
    # ----------------------------------------------------------------

    def browse_catalog(
        self,
        genre: Optional[str] = None,
        min_rating: float = 0.0,
        min_year: Optional[int] = None,
        max_year: Optional[int] = None,
        sort_by: str = "recommended",
        page: int = 1,
        page_size: int = 40
    ) -> Dict[str, Any]:
        """
        Browse the full movie catalog with filters, sorting, and pagination.
        Default sort ('recommended') interleaves long-tail/mid-tail gems with popular
        acclaimed films so Discover and Genre pages are always a balanced mix.
        """
        df = self.movies_df.copy()

        # Apply filters
        if genre:
            if genre.lower() == "indian":
                df = df[df['movieId'].isin(self.indian_movie_ids)]
            else:
                df = df[df['genres_list'].apply(lambda gl: genre in gl)]
        if min_rating > 0:
            df = df[df['bayesian_rating'] >= min_rating]
        if min_year:
            df = df[df['year'] >= min_year]
        if max_year:
            df = df[df['year'] <= max_year]

        total = len(df)

        if sort_by == "recommended":
            # Split into lesser-known (long-tail / mid-tail) and popular pools
            tail_mask = (df['rating_count'] < self.p75) | (df['long_tail_category'].isin(['LONG_TAIL', 'MID_TAIL']))
            tail_df = df[tail_mask].sort_values(by=['discovery_score', 'bayesian_rating'], ascending=[False, False])
            pop_df = df[~tail_mask].sort_values(by=['bayesian_rating', 'rating_count'], ascending=[False, False])

            tail_records = tail_df.to_dict('records')
            pop_records = pop_df.to_dict('records')

            # Interleave: 60% long-tail (3) / 40% popular (2) pattern per 5 movies
            ordered = []
            t_idx, p_idx = 0, 0
            while t_idx < len(tail_records) or p_idx < len(pop_records):
                for _ in range(3):
                    if t_idx < len(tail_records):
                        ordered.append(tail_records[t_idx])
                        t_idx += 1
                for _ in range(2):
                    if p_idx < len(pop_records):
                        ordered.append(pop_records[p_idx])
                        p_idx += 1

            start = (page - 1) * page_size
            end = start + page_size
            movies = [self._format_movie_card(m) for m in ordered[start:end]]
        else:
            # Explicit user sort
            if sort_by == "rating":
                df = df.sort_values('bayesian_rating', ascending=False)
            elif sort_by == "popularity":
                df = df.sort_values('popularity_score', ascending=False)
            elif sort_by == "year_desc":
                df = df.sort_values('year', ascending=False, na_position='last')
            elif sort_by == "year_asc":
                df = df.sort_values('year', ascending=True, na_position='last')
            elif sort_by == "rating_count":
                df = df.sort_values('rating_count', ascending=False)
            else:
                df = df.sort_values('bayesian_rating', ascending=False)

            start = (page - 1) * page_size
            end = start + page_size
            page_df = df.iloc[start:end]
            movies = [self._format_movie_card(row.to_dict()) for _, row in page_df.iterrows()]

        return {
            "movies": movies,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size
        }

    def get_movies_by_genre(
        self,
        genre: str,
        sort_by: str = "recommended",
        min_rating: float = 0.0,
        page: int = 1,
        page_size: int = 40
    ) -> Dict[str, Any]:
        """
        Returns ALL movies for a genre (not just underrated), paginated and sortable.
        """
        return self.browse_catalog(
            genre=genre,
            min_rating=min_rating,
            sort_by=sort_by,
            page=page,
            page_size=page_size
        )

    def get_all_genres_with_counts(self) -> List[Dict[str, Any]]:
        """Returns all genres with movie counts."""
        result = []
        for genre, movie_ids in sorted(self.genre_index.items()):
            if genre and genre != "(no genres listed)":
                result.append({
                    "name": genre,
                    "count": len(movie_ids)
                })
        result.sort(key=lambda x: x['count'], reverse=True)
        return result

    # ----------------------------------------------------------------
    # RECOMMENDATIONS: Long-tail focused with balanced mix
    # ----------------------------------------------------------------

    def get_long_tail_recommendations(
        self,
        user_genres: List[str],
        user_ratings: Dict[int, float],
        user_favourite_ids: List[int],
        user_watched_ids: List[int],
        target_count: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Generates a naturally mixed recommendation feed focused on long-tail discovery.
        Internally balances ~60% long-tail + ~40% highly-rated, interleaved seamlessly.
        No algorithm labels exposed.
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

        # Long-tail focused: 60% long-tail, 40% acclaimed
        lt_target = int(target_count * 0.6)
        hr_target = target_count - lt_target

        tail_candidates = []
        high_rated_candidates = []

        # Pull the columns used below into arrays so the hot loop doesn't build
        # a pandas Series for every one of the 27K+ catalog rows.
        movie_ids = self.movies_df['movieId'].to_numpy()
        bayesian_ratings = self.movies_df['bayesian_rating'].to_numpy()
        genres_by_movie = self.movies_df['genres_list'].tolist()
        categories = self.movies_df['long_tail_category'].to_numpy()
        popularity_scores = self.movies_df['popularity_score'].to_numpy()
        rating_counts = self.movies_df['rating_count'].to_numpy()
        titles = self.movies_df['title'].to_numpy()
        clean_titles = self.movies_df['clean_title'].to_numpy()
        years = self.movies_df['year'].to_numpy()
        avg_ratings = self.movies_df['avg_rating'].to_numpy()

        for i, (raw_id, raw_rating, genres, cat, raw_pop, raw_count) in enumerate(zip(
            movie_ids, bayesian_ratings, genres_by_movie, categories,
            popularity_scores, rating_counts
        )):
            m_id = int(raw_id)
            if m_id in watched_set:
                continue

            b_rating = float(raw_rating)
            if b_rating < 3.2:
                continue

            # Combined preference score
            pref = 0.55 * float(content_scores[i]) + 0.45 * float(cf_scores[i])
            overlap = sum(1 for g in genres if g in user_genres)
            if overlap > 0:
                pref += 0.12 * min(overlap, 3)

            year = years[i]
            cand = {
                "movieId": m_id,
                "title": str(titles[i]),
                "clean_title": str(clean_titles[i]),
                "year": int(year) if pd.notnull(year) else None,
                "genres": genres,
                "avg_rating": float(avg_ratings[i]),
                "bayesian_rating": b_rating,
                "rating_count": int(raw_count),
                "popularity_score": float(raw_pop),
            }
            cand['pref_score'] = min(1.0, pref)

            pop = float(raw_pop)
            rc = int(raw_count)

            # Long-Tail: lesser-known movies (low popularity, mid-tail/long-tail) with decent quality
            if (cat in ['LONG_TAIL', 'MID_TAIL'] or pop <= 40.0 or rc < self.p50) and b_rating >= 3.3:
                # Prioritize quality + relevance + rarity
                rank_score = 0.35 * (b_rating / 5.0) + 0.35 * cand['pref_score'] + 0.30 * ((100 - pop) / 100.0)
                cand['_rank'] = rank_score
                tail_candidates.append(cand)

            # Highly Rated: strong quality + sufficient ratings for consensus
            if b_rating >= 3.75 and rc >= self.p25:
                rank_score = 0.50 * (b_rating / 5.0) + 0.50 * cand['pref_score']
                cand['_rank'] = rank_score
                high_rated_candidates.append(cand)

        # Sort each pool
        tail_candidates.sort(key=lambda x: x['_rank'], reverse=True)
        high_rated_candidates.sort(key=lambda x: x['_rank'], reverse=True)

        selected: List[Dict[str, Any]] = []
        used_ids = set()

        # Pick long-tail candidates
        lt_selected = []
        for c in tail_candidates:
            if c['movieId'] not in used_ids:
                lt_selected.append(c)
                used_ids.add(c['movieId'])
                if len(lt_selected) >= lt_target:
                    break

        # Pick highly-rated candidates (no duplicates)
        hr_selected = []
        for c in high_rated_candidates:
            if c['movieId'] not in used_ids:
                hr_selected.append(c)
                used_ids.add(c['movieId'])
                if len(hr_selected) >= hr_target:
                    break

        # Interleave: 2 long-tail, 1 highly-rated pattern for natural mix
        lt_idx, hr_idx = 0, 0
        while lt_idx < len(lt_selected) or hr_idx < len(hr_selected):
            # Add up to 2 long-tail
            for _ in range(2):
                if lt_idx < len(lt_selected):
                    m = lt_selected[lt_idx]
                    m.pop('_rank', None)
                    selected.append(m)
                    lt_idx += 1
            # Add 1 highly-rated
            if hr_idx < len(hr_selected):
                m = hr_selected[hr_idx]
                m.pop('_rank', None)
                selected.append(m)
                hr_idx += 1

        return selected[:target_count]

    # Keep old method name for backwards compat
    def get_balanced_50_50_recommendations(
        self,
        user_genres: List[str],
        user_ratings: Dict[int, float],
        user_favourite_ids: List[int],
        user_watched_ids: List[int],
        target_count: int = 20
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Backward-compatible: returns the feed in the old format.
        Internally uses the new long-tail focused algorithm.
        """
        mixed = self.get_long_tail_recommendations(
            user_genres=user_genres,
            user_ratings=user_ratings,
            user_favourite_ids=user_favourite_ids,
            user_watched_ids=user_watched_ids,
            target_count=target_count
        )
        return {
            "long_tail_discoveries": [],
            "highly_rated_movies": [],
            "mixed_feed": mixed
        }

    def get_underrated_movies(
        self,
        genre: Optional[str] = None,
        min_quality: float = 3.5,
        top_k: int = 30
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
            results.append(card)
        return results

    def get_because_you_liked(self, movie_id: int, top_k: int = 12) -> List[Dict[str, Any]]:
        sims = self.content_engine.get_similar_movies(
            movie_id=movie_id,
            top_k=top_k,
            long_tail_only=False,
            min_bayesian_rating=3.2
        )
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
            results.append(c)
        return results
