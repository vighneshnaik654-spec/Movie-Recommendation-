import os
import re
import json
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional

from app.engine.bayesian import compute_bayesian_rating
from app.engine.long_tail_classifier import LongTailClassifier


class MovieLensPreprocessor:
    """
    High-performance, memory-efficient preprocessor for MovieLens datasets.
    Handles large datasets (up to 20M+ ratings) through streaming chunk aggregations
    to prevent memory overflow, and saves clean, ready-to-serve catalog structures.
    """

    def __init__(self, raw_data_dir: str, processed_data_dir: str):
        self.raw_data_dir = raw_data_dir
        self.processed_data_dir = processed_data_dir
        os.makedirs(self.processed_data_dir, exist_ok=True)

        self.movies_path = os.path.join(raw_data_dir, "movies.csv")
        self.ratings_path = os.path.join(raw_data_dir, "ratings.csv")
        self.tags_path = os.path.join(raw_data_dir, "tags.csv")
        self.links_path = os.path.join(raw_data_dir, "links.csv")

        self.catalog_output_path = os.path.join(processed_data_dir, "movies_catalog.parquet")
        self.tags_output_path = os.path.join(processed_data_dir, "movie_tags.parquet")
        self.ratings_subset_path = os.path.join(processed_data_dir, "ratings_cf_subset.parquet")
        self.metadata_output_path = os.path.join(processed_data_dir, "catalog_metadata.json")

    @staticmethod
    def extract_year(title: str) -> Optional[int]:
        match = re.search(r'\((\d{4})\)', str(title))
        return int(match.group(1)) if match else None

    @staticmethod
    def clean_title(title: str) -> str:
        # Removes the trailing year like ' (1995)' and strips whitespace
        clean = re.sub(r'\s*\(\d{4}\)\s*$', '', str(title)).strip()
        # Handle 'Toy Story, The' -> 'The Toy Story'
        match = re.match(r'^(.*),\s*(The|A|An)$', clean, re.IGNORECASE)
        if match:
            clean = f"{match.group(2)} {match.group(1)}"
        return clean

    def process_and_cache(self, chunksize: int = 2_000_000, max_cf_users: int = 6_000) -> Dict[str, Any]:
        """
        Executes end-to-end preprocessing:
        1. Loads movies metadata
        2. Aggregates ratings in memory-efficient chunks
        3. Computes Bayesian Weighted Ratings and empirical long-tail cutoffs
        4. Aggregates tags into semantic search tokens
        5. Extracts a dense user-movie interaction subset for collaborative filtering
        6. Persists processed outputs to parquet/json
        """
        print(f"Loading movies from {self.movies_path}...")
        movies_df = pd.read_csv(self.movies_path)
        movies_df['year'] = movies_df['title'].apply(self.extract_year)
        movies_df['clean_title'] = movies_df['title'].apply(self.clean_title)

        # Parse genres as list and string
        movies_df['genres_list'] = movies_df['genres'].apply(
            lambda g: [x.strip() for x in str(g).split('|') if x.strip() and x != '(no genres listed)']
        )

        # 2. Memory-efficient streaming aggregation of ratings
        print(f"Streaming ratings from {self.ratings_path}...")
        movie_counts = {}
        movie_sums = {}
        total_rating_rows = 0
        global_sum = 0.0

        # We also collect top active users for collaborative filtering subset
        user_activity = {}

        for chunk_idx, chunk in enumerate(pd.read_csv(self.ratings_path, chunksize=chunksize, usecols=['userId', 'movieId', 'rating'])):
            total_rating_rows += len(chunk)
            global_sum += float(chunk['rating'].sum())

            # Accumulate user rating counts
            u_counts = chunk['userId'].value_counts()
            for uid, count in u_counts.items():
                user_activity[uid] = user_activity.get(uid, 0) + count

            # Group by movie
            grp = chunk.groupby('movieId')['rating'].agg(['count', 'sum'])
            for m_id, row in grp.iterrows():
                movie_counts[m_id] = movie_counts.get(m_id, 0) + int(row['count'])
                movie_sums[m_id] = movie_sums.get(m_id, 0.0) + float(row['sum'])

            print(f"  Processed rating chunk {chunk_idx + 1} ({total_rating_rows:,} rows)...")

        global_mean = global_sum / max(total_rating_rows, 1)
        print(f"Total ratings processed: {total_rating_rows:,}. Global mean rating: {global_mean:.3f}")

        # Map rating counts and means back to movies
        movies_df['rating_count'] = movies_df['movieId'].map(movie_counts).fillna(0).astype(int)
        movies_df['rating_sum'] = movies_df['movieId'].map(movie_sums).fillna(0.0)
        movies_df['avg_rating'] = np.where(
            movies_df['rating_count'] > 0,
            (movies_df['rating_sum'] / movies_df['rating_count']).round(2),
            round(global_mean, 2)
        )
        movies_df.drop(columns=['rating_sum'], inplace=True)

        # 3. Bayesian average rating calculation
        print("Calculating Bayesian Weighted Ratings...")
        bayesian_sr, m_thresh, C_val = compute_bayesian_rating(
            movies_df['rating_count'],
            movies_df['avg_rating'],
            min_ratings_threshold=10.0,
            global_mean=global_mean
        )
        movies_df['bayesian_rating'] = bayesian_sr.round(2)

        # 4. Long-Tail Classification
        print("Classifying movies into Head, Mid-Tail, and Long-Tail...")
        classifier = LongTailClassifier(
            head_percentile=0.80,
            tail_percentile=0.20,
            underrated_min_quality=3.65,
            min_support_ratings=5
        )
        # We fit thresholds only on movies that have received at least 1 rating
        rated_counts = movies_df[movies_df['rating_count'] > 0]['rating_count']
        threshold_info = classifier.fit_thresholds(rated_counts)

        movies_df['long_tail_category'] = classifier.classify_series(movies_df['rating_count'])
        movies_df['popularity_score'] = classifier.compute_popularity_score(movies_df['rating_count'])
        movies_df['discovery_score'] = classifier.compute_discovery_score(
            movies_df['bayesian_rating'],
            movies_df['popularity_score'],
            movies_df['rating_count']
        )
        movies_df['is_underrated'] = classifier.identify_underrated(
            movies_df['bayesian_rating'],
            movies_df['long_tail_category'],
            movies_df['rating_count']
        )

        # 5. Process tags
        print(f"Loading and processing tags from {self.tags_path}...")
        movie_tags_dict = {}
        if os.path.exists(self.tags_path):
            tags_df = pd.read_csv(self.tags_path, usecols=['movieId', 'tag'])
            tags_df = tags_df.dropna(subset=['tag'])
            tags_df['clean_tag'] = tags_df['tag'].astype(str).str.strip().str.lower()
            tags_df = tags_df[tags_df['clean_tag'].str.len() > 0]
            # Group by movie, unique clean tags joined by space
            tag_grp = tags_df.groupby('movieId')['clean_tag'].apply(lambda x: " ".join(sorted(set(str(item) for item in x))))
            movie_tags_dict = tag_grp.to_dict()

        movies_df['tags_string'] = movies_df['movieId'].map(movie_tags_dict).fillna("")

        # Save primary catalog
        print(f"Saving catalog to {self.catalog_output_path}...")
        try:
            movies_df.to_parquet(self.catalog_output_path, index=False)
        except Exception as e:
            print(f"Parquet engine not available ({e}), saving to pickle/feather...")
            self.catalog_output_path = os.path.join(self.processed_data_dir, "movies_catalog.pkl")
            movies_df.to_pickle(self.catalog_output_path)

        # 6. Extract collaborative filtering rating subset (top active users)
        print(f"Selecting top {max_cf_users} active users for CF matrix subset...")
        sorted_users = sorted(user_activity.items(), key=lambda x: x[1], reverse=True)
        top_user_ids = set([u[0] for u in sorted_users[:max_cf_users]])

        # Stream ratings again to collect rows for top users
        cf_rows = []
        for chunk in pd.read_csv(self.ratings_path, chunksize=chunksize, usecols=['userId', 'movieId', 'rating']):
            subset = chunk[chunk['userId'].isin(top_user_ids)]
            if not subset.empty:
                cf_rows.append(subset)
        
        if cf_rows:
            cf_df = pd.concat(cf_rows, ignore_index=True)
            print(f"CF subset created: {len(cf_df):,} ratings across {cf_df['userId'].nunique():,} users and {cf_df['movieId'].nunique():,} movies.")
            try:
                cf_df.to_parquet(self.ratings_subset_path, index=False)
            except Exception as e:
                self.ratings_subset_path = os.path.join(self.processed_data_dir, "ratings_cf_subset.pkl")
                cf_df.to_pickle(self.ratings_subset_path)
        else:
            print("Warning: CF subset was empty.")

        # Save metadata summary
        summary = {
            "total_movies": int(len(movies_df)),
            "total_ratings": int(total_rating_rows),
            "global_mean_rating": float(round(global_mean, 3)),
            "bayesian_smoothing_m": float(m_thresh),
            "thresholds": threshold_info,
            "category_distribution": {
                "HEAD": int((movies_df['long_tail_category'] == 'HEAD').sum()),
                "MID_TAIL": int((movies_df['long_tail_category'] == 'MID_TAIL').sum()),
                "LONG_TAIL": int((movies_df['long_tail_category'] == 'LONG_TAIL').sum())
            },
            "underrated_gems_count": int(movies_df['is_underrated'].sum())
        }

        with open(self.metadata_output_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        print("Preprocessing successfully completed!")
        print(json.dumps(summary, indent=2))
        return summary
