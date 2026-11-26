import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel


class ContentBasedRecommender:
    """
    Content-Based Recommendation Engine using TF-IDF on:
    - Movie Genres (weighted heavily)
    - User-generated Tags (atmospheric, mind-bending, surreal, etc.)
    - Title keywords
    """

    def __init__(self, movies_df: pd.DataFrame, max_features: int = 5000):
        self.movies_df = movies_df.copy()
        self.max_features = max_features
        self.movie_id_to_idx: Dict[int, int] = {}
        self.idx_to_movie_id: Dict[int, int] = {}
        self.tfidf_matrix = None
        self.vectorizer = None
        self._fit()

    def _fit(self):
        """
        Builds the text feature corpus and calculates TF-IDF matrix.
        """
        # Create unique mappings
        for idx, m_id in enumerate(self.movies_df['movieId']):
            self.movie_id_to_idx[m_id] = idx
            self.idx_to_movie_id[idx] = m_id

        # Combine genres (repeated 2x for importance) and tags
        corpus = []
        for _, row in self.movies_df.iterrows():
            genres_clean = " ".join([g.lower().replace("-", "").replace(" ", "") for g in row.get('genres_list', [])])
            tags_clean = str(row.get('tags_string', '')).lower()
            clean_title = str(row.get('clean_title', '')).lower()
            # Boost genre relevance by repeating
            doc = f"{genres_clean} {genres_clean} {tags_clean} {clean_title}"
            corpus.append(doc)

        self.vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            stop_words='english',
            sublinear_tf=True
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
        print(f"Content-Based TF-IDF matrix built: shape {self.tfidf_matrix.shape}")

    def get_similar_movies(
        self,
        movie_id: int,
        top_k: int = 20,
        long_tail_only: bool = False,
        min_bayesian_rating: float = 3.2,
        exclude_ids: Optional[List[int]] = None
    ) -> List[Dict[str, Any]]:
        """
        Finds movies similar to a target movie using cosine similarity over TF-IDF vectors.
        Prioritizes long-tail and high-quality candidates when requested.
        """
        if movie_id not in self.movie_id_to_idx:
            return []

        target_idx = self.movie_id_to_idx[movie_id]
        target_vec = self.tfidf_matrix[target_idx]

        # Cosine similarity against all movies
        similarities = linear_kernel(target_vec, self.tfidf_matrix).flatten()

        # Sort indices by similarity descending
        ranked_indices = np.argsort(-similarities)

        results = []
        exclude_set = set(exclude_ids or [])
        exclude_set.add(movie_id)

        for idx in ranked_indices:
            sim = float(similarities[idx])
            if sim <= 0.001:
                break

            m_id = self.idx_to_movie_id[idx]
            if m_id in exclude_set:
                continue

            row = self.movies_df.iloc[idx]

            # Long-tail constraint
            if long_tail_only and row.get('long_tail_category') == 'HEAD':
                continue

            # Quality constraint
            if row.get('bayesian_rating', 0.0) < min_bayesian_rating:
                continue

            results.append({
                "movieId": int(m_id),
                "title": str(row['title']),
                "clean_title": str(row['clean_title']),
                "year": int(row['year']) if pd.notnull(row['year']) else None,
                "genres": row['genres_list'],
                "avg_rating": float(row['avg_rating']),
                "bayesian_rating": float(row['bayesian_rating']),
                "rating_count": int(row['rating_count']),
                "long_tail_category": str(row['long_tail_category']),
                "popularity_score": float(row['popularity_score']),
                "discovery_score": float(row['discovery_score']),
                "similarity_score": round(sim, 4),
                "match_reason": f"Content similarity ({round(sim * 100)}%) with {self.movies_df.iloc[target_idx]['clean_title']}"
            })

            if len(results) >= top_k:
                break

        return results

    def score_candidates_for_user_profile(
        self,
        preferred_genres: List[str],
        liked_movie_ids: List[int],
        mood_keywords: Optional[List[str]] = None
    ) -> np.ndarray:
        """
        Builds a composite user preference vector and computes cosine similarity
        against all movies in the catalog.
        """
        profile_tokens = []
        # Add genre tokens with higher weight
        for g in preferred_genres:
            clean_g = g.lower().replace("-", "").replace(" ", "")
            profile_tokens.extend([clean_g, clean_g, clean_g])

        # Add mood keywords
        if mood_keywords:
            for m in mood_keywords:
                profile_tokens.append(m.lower().strip())

        # If user has liked movies, mix their vector representations
        liked_indices = [self.movie_id_to_idx[mid] for mid in liked_movie_ids if mid in self.movie_id_to_idx]

        if liked_indices and self.vectorizer:
            liked_matrix = self.tfidf_matrix[liked_indices]
            mean_liked_vec = np.asarray(liked_matrix.mean(axis=0))
            if profile_tokens:
                text_doc = " ".join(profile_tokens)
                text_vec = self.vectorizer.transform([text_doc]).toarray()
                combined_vec = 0.5 * mean_liked_vec + 0.5 * text_vec
            else:
                combined_vec = mean_liked_vec
        elif profile_tokens and self.vectorizer:
            text_doc = " ".join(profile_tokens)
            combined_vec = self.vectorizer.transform([text_doc]).toarray()
        else:
            # Fallback uniform
            return np.zeros(self.tfidf_matrix.shape[0])

        sims = linear_kernel(combined_vec, self.tfidf_matrix).flatten()
        return sims
