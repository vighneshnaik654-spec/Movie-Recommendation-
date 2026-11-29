import os
import joblib
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity


class CollaborativeFilteringRecommender:
    """
    Matrix Factorization Collaborative Filtering using TruncatedSVD
    over the user-item rating interaction matrix.

    Extracts dense latent factors (embeddings) for movies and users,
    enabling collaborative discovery of lesser-known movies that share
    latent aesthetic and thematic appeal with known favorites.
    """

    def __init__(
        self,
        ratings_df: Optional[pd.DataFrame] = None,
        model_cache_path: Optional[str] = None,
        n_components: int = 64,
        random_state: int = 42
    ):
        self.n_components = n_components
        self.random_state = random_state
        self.model_cache_path = model_cache_path

        self.movie_id_to_idx: Dict[int, int] = {}
        self.idx_to_movie_id: Dict[int, int] = {}
        self.user_id_to_idx: Dict[int, int] = {}
        self.idx_to_user_id: Dict[int, int] = {}

        self.movie_factors: Optional[np.ndarray] = None  # Shape: (num_movies, n_components)
        self.svd_model: Optional[TruncatedSVD] = None
        self.movie_mean_ratings: Dict[int, float] = {}

        if model_cache_path and os.path.exists(model_cache_path):
            self._load_cached_model(model_cache_path)
        elif ratings_df is not None:
            self.fit(ratings_df)
            if model_cache_path:
                self.save_model(model_cache_path)

    def fit(self, ratings_df: pd.DataFrame):
        """
        Builds sparse user-movie interaction matrix and computes SVD.
        """
        print(f"Fitting TruncatedSVD CF model on {len(ratings_df):,} ratings...")
        unique_movies = ratings_df['movieId'].unique()
        unique_users = ratings_df['userId'].unique()

        self.movie_id_to_idx = {mid: idx for idx, mid in enumerate(unique_movies)}
        self.idx_to_movie_id = {idx: mid for mid, idx in self.movie_id_to_idx.items()}
        self.user_id_to_idx = {uid: idx for idx, uid in enumerate(unique_users)}
        self.idx_to_user_id = {idx: uid for uid, idx in self.user_id_to_idx.items()}

        row_indices = ratings_df['userId'].map(self.user_id_to_idx).values
        col_indices = ratings_df['movieId'].map(self.movie_id_to_idx).values
        ratings_values = ratings_df['rating'].values

        # Sparse user-item matrix: shape (num_users, num_movies)
        num_users = len(unique_users)
        num_movies = len(unique_movies)
        interaction_matrix = csr_matrix(
            (ratings_values, (row_indices, col_indices)),
            shape=(num_users, num_movies),
            dtype=np.float32
        )

        print(f"Interaction matrix shape: {interaction_matrix.shape} (sparsity: {100 - (len(ratings_df) / (num_users * num_movies) * 100):.2f}%)")

        self.svd_model = TruncatedSVD(
            n_components=self.n_components,
            random_state=self.random_state,
            algorithm='randomized'
        )
        # svd_model.components_ has shape (n_components, num_movies)
        self.svd_model.fit(interaction_matrix)

        # Transpose components to get movie factors: shape (num_movies, n_components)
        raw_movie_factors = self.svd_model.components_.T

        # Normalize movie factors to unit vectors for fast cosine similarity
        norms = np.linalg.norm(raw_movie_factors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        self.movie_factors = raw_movie_factors / norms

        print(f"TruncatedSVD fitted successfully. Explained variance ratio sum: {self.svd_model.explained_variance_ratio_.sum():.4f}")

    def save_model(self, path: str):
        payload = {
            "movie_id_to_idx": self.movie_id_to_idx,
            "idx_to_movie_id": self.idx_to_movie_id,
            "movie_factors": self.movie_factors,
            "n_components": self.n_components
        }
        os.makedirs(os.path.dirname(path), exist_ok=True)
        joblib.dump(payload, path)
        print(f"Collaborative filtering model saved to {path}")

    def _load_cached_model(self, path: str):
        payload = joblib.load(path)
        self.movie_id_to_idx = payload["movie_id_to_idx"]
        self.idx_to_movie_id = payload["idx_to_movie_id"]
        self.movie_factors = payload["movie_factors"]
        self.n_components = payload["n_components"]
        print(f"Collaborative filtering model loaded from cache: {self.movie_factors.shape[0]} movies.")

    def get_latent_similar_movies(self, movie_id: int, top_k: int = 20) -> List[Dict[str, Any]]:
        """
        Finds movies that have high latent collaborative similarity
        (co-rated similarly by users with shared tastes).
        """
        if self.movie_factors is None or movie_id not in self.movie_id_to_idx:
            return []

        idx = self.movie_id_to_idx[movie_id]
        target_vec = self.movie_factors[idx:idx+1]  # Shape (1, d)

        # Dot product with all normalized movie factors
        sims = np.dot(self.movie_factors, target_vec.T).flatten()
        top_indices = np.argsort(-sims)

        results = []
        for i in top_indices:
            if i == idx:
                continue
            m_id = self.idx_to_movie_id[i]
            score = float(sims[i])
            if score <= 0.05:
                break
            results.append({
                "movieId": m_id,
                "cf_similarity": round(score, 4)
            })
            if len(results) >= top_k:
                break
        return results

    def score_candidates_for_user(
        self,
        user_ratings: Dict[int, float],
        liked_movie_ids: List[int],
        all_movie_ids: List[int]
    ) -> np.ndarray:
        """
        Infers user's latent preference vector from their rated/favourite movies,
        then projects across all catalog movies.
        """
        if self.movie_factors is None:
            return np.zeros(len(all_movie_ids))

        # Build user vector as weighted average of liked/rated movie latent factors
        user_vector = np.zeros(self.n_components, dtype=np.float32)
        total_weight = 0.0

        for mid, rating in user_ratings.items():
            if mid in self.movie_id_to_idx:
                m_idx = self.movie_id_to_idx[mid]
                weight = float(rating - 2.5)  # Center rating: 5.0 -> +2.5, 1.0 -> -1.5
                user_vector += weight * self.movie_factors[m_idx]
                total_weight += abs(weight)

        for mid in liked_movie_ids:
            if mid in self.movie_id_to_idx and mid not in user_ratings:
                m_idx = self.movie_id_to_idx[mid]
                user_vector += 2.0 * self.movie_factors[m_idx]
                total_weight += 2.0

        if total_weight > 0:
            norm = np.linalg.norm(user_vector)
            if norm > 0:
                user_vector /= norm

        # Map catalog IDs to latent-factor rows once, then score them in one
        # vectorized operation instead of calling NumPy once per movie.
        scores = np.zeros(len(all_movie_ids), dtype=np.float32)
        if total_weight > 0:
            factor_indices = np.fromiter(
                (self.movie_id_to_idx.get(mid, -1) for mid in all_movie_ids),
                dtype=np.int64,
                count=len(all_movie_ids)
            )
            valid = factor_indices >= 0
            raw_similarities = self.movie_factors[factor_indices[valid]] @ user_vector
            scores[valid] = np.maximum(0.0, (raw_similarities + 1.0) / 2.0)

        return scores
