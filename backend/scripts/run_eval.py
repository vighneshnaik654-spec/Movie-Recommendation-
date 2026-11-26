import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.engine.evaluator import RecommendationEvaluator

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    processed_dir = os.path.join(base_dir, "data", "processed")

    print("Running offline evaluation benchmark (Precision@10, Recall@10, NDCG@10, Coverage, Tail %, Diversity)...")
    evaluator = RecommendationEvaluator(processed_dir)
    results = evaluator.run_evaluation(num_test_users=120, k=10)

    print("\n--- Model Benchmark Results ---")
    print(f"{'Model Name':<40} | {'Prec@10':<8} | {'Recall@10':<10} | {'NDCG@10':<8} | {'Coverage%':<10} | {'Tail Rec%':<10} | {'Diversity':<9}")
    print("-" * 115)
    for m in results["models_comparison"]:
        print(f"{m['model_name']:<40} | {m['precision_at_k']:<8.4f} | {m['recall_at_k']:<10.4f} | {m['ndcg_at_k']:<8.4f} | {m['catalog_coverage_pct']:<10.2f} | {m['long_tail_rec_pct']:<10.2f} | {m['intra_list_diversity']:<9.4f}")

    print("\nEvaluation completed and saved to evaluation_results.json")

if __name__ == "__main__":
    main()
