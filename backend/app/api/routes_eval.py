import os
import json
from fastapi import APIRouter, Query, BackgroundTasks
from app.config import settings
from app.engine.evaluator import RecommendationEvaluator

router = APIRouter(prefix="/analytics", tags=["Evaluation & Analytics"])

evaluator = RecommendationEvaluator(settings.DATA_PROCESSED_DIR)


@router.get("/evaluation")
def get_evaluation_metrics():
    """
    Returns empirical comparison metrics for:
    1. Popularity Recommender
    2. Conventional SVD Recommender
    3. Proposed Long-Tail Hybrid Recommender
    """
    results_path = os.path.join(settings.DATA_PROCESSED_DIR, "evaluation_results.json")
    if os.path.exists(results_path):
        with open(results_path, "r", encoding="utf-8") as f:
            return json.load(f)

    # Run on demand if not yet cached
    return evaluator.run_evaluation(num_test_users=100, k=10)


@router.post("/evaluation/recalculate")
def trigger_recalculation(num_users: int = Query(100, ge=20, le=300)):
    """
    Re-runs the offline benchmark suite.
    """
    return evaluator.run_evaluation(num_test_users=num_users, k=10)
