import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional


class PersonalizedReranker:
    """
    Stage 2: Multi-Objective Personalized Reranker.
    Combines:
    1. Movie Quality (Bayesian Weighted Rating)
    2. User Preference Match (Content profile + Collaborative latent signals + genre match)
    3. Long-Tail Discovery Value (penalizing mainstream blockbusters, boosting high-quality niche gems)
    4. Diversity & Novelty (Maximal Marginal Relevance to avoid genre saturation)

    Configurable formula default:
    Final Score = 35% Movie Quality + 30% User Preference Match + 25% Long-Tail Discovery + 10% Diversity
    """

    def __init__(
        self,
        weight_quality: float = 0.35,
        weight_preference: float = 0.30,
        weight_discovery: float = 0.25,
        weight_diversity: float = 0.10,
        target_tail_ratio: float = 0.75
    ):
        self.w_quality = weight_quality
        self.w_preference = weight_preference
        self.w_discovery = weight_discovery
        self.w_diversity = weight_diversity
        self.target_tail_ratio = target_tail_ratio

    def rerank(
        self,
        candidates: List[Dict[str, Any]],
        user_genres: List[str],
        user_liked_titles: List[str],
        top_k: int = 20,
        enforce_tail_target: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Reranks candidate movies and injects diversity-aware selection.
        """
        if not candidates:
            return []

        # Normalize quality: Bayesian rating (typically 1.0 to 5.0) -> [0, 1]
        for c in candidates:
            b_rating = float(c.get('bayesian_rating', 3.0))
            c['norm_quality'] = max(0.0, min(1.0, (b_rating - 1.0) / 4.0))

            # Preference score is already normalized [0, 1] from content + CF
            pref = float(c.get('preference_score', 0.5))
            c['norm_preference'] = pref

            # Discovery score: discovery_score / 100
            disc = float(c.get('discovery_score', 50.0))
            c['norm_discovery'] = max(0.0, min(1.0, disc / 100.0))

            # Long-tail booster: boost non-head movies
            cat = c.get('long_tail_category', 'LONG_TAIL')
            if cat == 'LONG_TAIL':
                tail_boost = 1.15
            elif cat == 'MID_TAIL':
                tail_boost = 1.05
            else:
                tail_boost = 0.85
            c['tail_boost'] = tail_boost

        # Greedy selection with genre diversity penalty (Maximal Marginal Relevance approach)
        selected: List[Dict[str, Any]] = []
        remaining = candidates.copy()
        genre_frequency: Dict[str, int] = {}

        # If enforcing tail target (e.g. 70-80% tail), partition or bias
        desired_tail_count = int(np.round(top_k * self.target_tail_ratio)) if enforce_tail_target else 0
        tail_selected_count = 0

        while len(selected) < top_k and remaining:
            best_idx = -1
            best_composite_score = -1.0

            for i, cand in enumerate(remaining):
                # Calculate diversity score: penalize genres that are already heavily represented in selected
                cand_genres = cand.get('genres', [])
                max_genre_count = max([genre_frequency.get(g, 0) for g in cand_genres], default=0)
                # Diversity factor decays with saturation: 1.0 -> 0.7 -> 0.4 -> 0.1
                diversity_factor = max(0.1, 1.0 - (max_genre_count * 0.25))

                # Composite score
                raw_score = (
                    self.w_quality * cand['norm_quality'] +
                    self.w_preference * cand['norm_preference'] +
                    self.w_discovery * (cand['norm_discovery'] * cand['tail_boost']) +
                    self.w_diversity * diversity_factor
                )

                # If we need more tail items to satisfy target_tail_ratio and this is a tail item, give dynamic encouragement
                is_tail = cand.get('long_tail_category') in ['LONG_TAIL', 'MID_TAIL']
                if enforce_tail_target and tail_selected_count < desired_tail_count and is_tail:
                    raw_score *= 1.08

                if raw_score > best_composite_score:
                    best_composite_score = raw_score
                    best_idx = i

            if best_idx == -1:
                break

            chosen = remaining.pop(best_idx)

            # Assign final user-facing match score (0-100%)
            # Clip between 55% and 99% for realistic intuitive user presentation
            final_match = int(np.clip(best_composite_score * 100.0, 55, 98))
            chosen['match_score'] = final_match

            # Update genre frequency
            for g in chosen.get('genres', []):
                genre_frequency[g] = genre_frequency.get(g, 0) + 1

            if chosen.get('long_tail_category') in ['LONG_TAIL', 'MID_TAIL']:
                tail_selected_count += 1

            # Generate natural explanation
            chosen['recommendation_reason'] = self._generate_explanation(chosen, user_genres, user_liked_titles)
            selected.append(chosen)

        return selected

    def _generate_explanation(self, movie: Dict[str, Any], user_genres: List[str], user_liked_titles: List[str]) -> str:
        """
        Generates realistic, grounded explanations for why the movie is recommended.
        """
        cat = movie.get('long_tail_category', 'LONG_TAIL')
        b_rating = movie.get('bayesian_rating', 0.0)
        genres = movie.get('genres', [])
        overlap_genres = [g for g in genres if g in user_genres]

        if overlap_genres and cat in ['LONG_TAIL', 'MID_TAIL'] and b_rating >= 3.65:
            return f"Underrated {overlap_genres[0]} gem with an impressive {b_rating:.1f} rating."
        elif user_liked_titles and movie.get('similarity_score', 0) > 0.2:
            ref = user_liked_titles[0]
            return f"Recommended for fans of {ref} seeking lesser-known alternatives."
        elif cat == 'LONG_TAIL' and b_rating >= 3.5:
            return f"A critically appreciated long-tail discovery overlooked by mainstream audiences."
        elif overlap_genres:
            return f"Matches your affinity for {', '.join(overlap_genres[:2])} films."
        else:
            return f"High-quality discovery with strong community praise ({b_rating:.1f}/5.0)."
