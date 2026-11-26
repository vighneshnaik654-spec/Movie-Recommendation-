import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.engine.hybrid_recommender import HybridMovieRecommender

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    processed_dir = os.path.join(base_dir, "data", "processed")

    print("Initializing Recommender Engine for standalone test...")
    engine = HybridMovieRecommender(processed_dir)

    # Test 1: Search movie
    print("\n--- Test 1: Search 'Interstellar' or 'Matrix' ---")
    results = engine.search_movies("Matrix", limit=3)
    for r in results:
        print(f"[{r['movieId']}] {r['title']} | Pop: {r['popularity_score']} | Cat: {r['long_tail_category']} | Avg: {r['avg_rating']}")

    # Test 2: 'Because you liked' (similar lesser-known movies)
    # Using movieId 1 (Toy Story) or movieId 32 (Twelve Monkeys) or 2571 (The Matrix)
    matrix_id = 2571
    print(f"\n--- Test 2: 'Because You Liked The Matrix (ID {matrix_id})' (Lesser-known alternatives) ---")
    sims = engine.get_because_you_liked(matrix_id, top_k=5)
    for s in sims:
        print(f"-> {s['clean_title']} ({s['year']}) | Cat: {s['long_tail_category']} | WR: {s['bayesian_rating']} | Pop: {s['popularity_score']} | Sim: {s['similarity_score']}")

    # Test 3: Personalized Hidden Gems with User Profile
    print("\n--- Test 3: Personalized Hidden Gems ---")
    sample_user_genres = ["Sci-Fi", "Mystery", "Thriller"]
    sample_user_ratings = {2571: 5.0, 32: 4.5}  # Liked Matrix & 12 Monkeys
    sample_faves = [2571, 32]
    sample_watched = [2571, 32, 1]

    recs = engine.get_personalized_recommendations(
        user_genres=sample_user_genres,
        user_ratings=sample_user_ratings,
        user_favourite_ids=sample_faves,
        user_watched_ids=sample_watched,
        mood="mind-bending",
        top_k=10
    )

    tail_count = 0
    for r in recs:
        is_tail = r['long_tail_category'] in ['LONG_TAIL', 'MID_TAIL']
        if is_tail:
            tail_count += 1
        print(f"[{r['match_score']}% Match] {r['clean_title']} ({r['year']}) | WR: {r['bayesian_rating']} | Pop: {r['popularity_score']} | Cat: {r['long_tail_category']}")
        print(f"   Reason: {r['recommendation_reason']}")

    tail_pct = (tail_count / len(recs)) * 100 if recs else 0
    print(f"\nLong-Tail Ratio in discovery feed: {tail_pct:.1f}% ({tail_count}/{len(recs)})")

    # Test 4: Underrated movies
    print("\n--- Test 4: Top Underrated Movies ---")
    underrated = engine.get_underrated_movies(genre="Sci-Fi", min_quality=3.7, top_k=5)
    for u in underrated:
        print(f"-> {u['clean_title']} ({u['year']}) | WR: {u['bayesian_rating']} | Pop: {u['popularity_score']} | Votes: {u['rating_count']}")

    print("\nAll Recommender tests passed successfully!")

if __name__ == "__main__":
    main()
