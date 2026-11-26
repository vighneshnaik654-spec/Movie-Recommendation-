import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple


class LongTailClassifier:
    """
    Classifies movies into Head, Mid-Tail, and Long-Tail based on interaction frequency
    (rating counts), and computes discovery & popularity metrics.

    Power-law distribution background:
    In entertainment and e-commerce catalogs, interactions follow a power-law (Pareto) curve:
    - Head (top ~20% of interaction volume / movies with massive rating volume):
      Blockbusters, mainstream cult hits (e.g., The Matrix, Forrest Gump).
    - Mid-Tail (middle ~60% of interaction volume):
      Well-known films, moderate box-office hits, established indie directors.
    - Long-Tail (bottom ~20% of interaction volume):
      Lesser-known, niche, arthouse, festival, foreign, or overlooked films.

    Limitations of Pure Percentile-Based Classification:
    1. Low Popularity != High Quality: Many movies in the long-tail have few ratings simply
       because they are objectively low quality, amateurish, or poorly produced.
    2. Zero-Rating Tail: A substantial portion of catalog items may have 0 or 1 rating.
       A naive percentile cut without Bayesian smoothing would treat random noise as discovery gems.
    3. Hence, we combine percentile thresholding with Bayesian Average Rating (WR) and
       minimum support filtering so that our "Hidden Gems" are statistically robust.
    """

    def __init__(
        self,
        head_percentile: float = 0.80,   # Top 20% by rating count
        tail_percentile: float = 0.20,   # Bottom 20% by rating count
        underrated_min_quality: float = 3.65,
        min_support_ratings: int = 5
    ):
        self.head_percentile = head_percentile
        self.tail_percentile = tail_percentile
        self.underrated_min_quality = underrated_min_quality
        self.min_support_ratings = min_support_ratings
        self.head_threshold: float = 0.0
        self.tail_threshold: float = 0.0
        self.max_rating_count: float = 1.0

    def fit_thresholds(self, rating_counts: pd.Series) -> Dict[str, Any]:
        """
        Calculates empirical cutoff points from actual dataset rating counts.
        """
        valid_counts = rating_counts[rating_counts >= 0]
        if len(valid_counts) == 0:
            self.tail_threshold = 5.0
            self.head_threshold = 50.0
            self.max_rating_count = 100.0
        else:
            self.tail_threshold = float(valid_counts.quantile(self.tail_percentile))
            self.head_threshold = float(valid_counts.quantile(self.head_percentile))
            self.max_rating_count = float(valid_counts.max())

        # Ensure sensible non-zero boundaries
        if self.tail_threshold < 1.0:
            self.tail_threshold = 1.0
        if self.head_threshold <= self.tail_threshold:
            self.head_threshold = self.tail_threshold + 10.0

        return {
            "tail_threshold": self.tail_threshold,
            "head_threshold": self.head_threshold,
            "max_rating_count": self.max_rating_count,
            "head_percentile": self.head_percentile,
            "tail_percentile": self.tail_percentile,
            "total_movies": int(len(rating_counts))
        }

    def classify_series(self, rating_counts: pd.Series) -> pd.Series:
        """
        Classifies each movie into 'HEAD', 'MID_TAIL', or 'LONG_TAIL'.
        """
        categories = pd.Series(index=rating_counts.index, dtype="object")
        categories[rating_counts > self.head_threshold] = "HEAD"
        categories[(rating_counts >= self.tail_threshold) & (rating_counts <= self.head_threshold)] = "MID_TAIL"
        categories[rating_counts < self.tail_threshold] = "LONG_TAIL"
        return categories.fillna("LONG_TAIL")

    def compute_popularity_score(self, rating_counts: pd.Series) -> pd.Series:
        """
        Computes a normalized popularity score between 0.0 and 100.0 using log-scaling.
        Log-scaling is required because raw rating counts follow a heavy Pareto distribution;
        linear scaling would compress 99% of movies into the 0-5 range.
        """
        max_log = np.log1p(max(self.max_rating_count, 1.0))
        log_counts = np.log1p(rating_counts.clip(lower=0))
        scores = (log_counts / max_log) * 100.0
        return scores.round(1)

    def compute_discovery_score(
        self,
        bayesian_ratings: pd.Series,
        popularity_scores: pd.Series,
        rating_counts: pd.Series
    ) -> pd.Series:
        """
        Computes a specialized 'Long-Tail Discovery Score' (0.0 to 100.0).
        High discovery score requires:
        1. High Bayesian Quality rating (e.g. 4.0/5.0).
        2. Low-to-moderate popularity (higher reward for lesser-known items).
        3. Sufficient minimum support (v >= min_support_ratings) so we don't reward
           obscure movies with 1 rating.
        """
        # Normalized quality: 0 to 1 (from 1.0 - 5.0 scale)
        norm_quality = (bayesian_ratings - 1.0) / 4.0
        norm_quality = norm_quality.clip(lower=0.0, upper=1.0)

        # Rarity bonus: higher when popularity is lower (0 to 1)
        # We use a gentle square-root curve so mid-tail gems also retain strong discovery value
        norm_pop = (popularity_scores / 100.0).clip(lower=0.0, upper=1.0)
        rarity_factor = np.sqrt(1.0 - norm_pop)

        # Support confidence penalty for extremely low rating counts
        # e.g., if v < min_support_ratings, apply a smooth discount
        support_factor = np.clip(rating_counts / max(self.min_support_ratings, 1), 0.2, 1.0)

        # Discovery score is weighted combination
        raw_discovery = (norm_quality * 0.55 + rarity_factor * 0.45) * support_factor * 100.0
        return raw_discovery.round(1)

    def identify_underrated(
        self,
        bayesian_ratings: pd.Series,
        categories: pd.Series,
        rating_counts: pd.Series
    ) -> pd.Series:
        """
        Identifies whether a movie qualifies as an 'Underrated Gem':
        - Bayesian rating >= underrated_min_quality (e.g. 3.65 / 5.0)
        - Not in HEAD (belongs to MID_TAIL or LONG_TAIL)
        - Has at least min_support_ratings to ensure reliability
        """
        is_high_quality = bayesian_ratings >= self.underrated_min_quality
        is_not_head = categories != "HEAD"
        has_support = rating_counts >= self.min_support_ratings

        return is_high_quality & is_not_head & has_support
