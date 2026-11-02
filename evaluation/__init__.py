"""Shared ranking evaluator and train-only recommendation baselines."""

from .baselines import popularity_scores, random_scores
from .ranking import EvaluationResult, evaluate

__all__ = ["EvaluationResult", "evaluate", "popularity_scores", "random_scores"]
