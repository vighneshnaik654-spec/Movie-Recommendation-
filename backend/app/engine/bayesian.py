import numpy as np
import pandas as pd
from typing import Tuple, Optional


def compute_bayesian_rating(
    rating_count: pd.Series,
    rating_mean: pd.Series,
    min_ratings_threshold: Optional[float] = None,
    global_mean: Optional[float] = None,
    m_percentile: float = 0.25
) -> Tuple[pd.Series, float, float]:
    """
    Computes Bayesian Average Rating (Weighted Rating) for movies:
        WR = (v / (v + m)) * R + (m / (v + m)) * C

    Where:
        v = number of ratings for the movie (rating_count)
        R = average rating for the movie (rating_mean)
        m = minimum ratings required to be listed (smoothing parameter)
        C = mean rating across the entire dataset (global_mean)

    This prevents movies with only 1 or 2 ratings (e.g., a single 5.0 rating)
    from receiving an unrealistically high recommendation score.

    Returns:
        (weighted_ratings, m_threshold, global_mean)
    """
    v = rating_count.astype(float)
    R = rating_mean.astype(float)

    # Compute global mean rating C if not provided
    if global_mean is None:
        # Weighted average of ratings
        total_votes = v.sum()
        if total_votes > 0:
            C = float((v * R).sum() / total_votes)
        else:
            C = 3.5
    else:
        C = float(global_mean)

    # Compute smoothing threshold m if not provided
    if min_ratings_threshold is None:
        # Use m_percentile of rating counts where v > 0, with a floor of 5
        positive_v = v[v > 0]
        if len(positive_v) > 0:
            m = float(max(5.0, positive_v.quantile(m_percentile)))
        else:
            m = 5.0
    else:
        m = float(min_ratings_threshold)

    # Compute Bayesian Weighted Rating
    # If a movie has 0 ratings, its score defaults to C
    denominator = v + m
    wr = np.where(denominator > 0, (v / denominator) * R + (m / denominator) * C, C)
    
    return pd.Series(wr, index=rating_count.index, name="bayesian_rating"), m, C
