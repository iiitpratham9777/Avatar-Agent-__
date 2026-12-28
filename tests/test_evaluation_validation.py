from app.tools.evaluation import validate_evaluation, fallback_evaluation
import pytest


def test_valid_evaluation_accepted():
    data = {
        "overall_score": 7.0,
        "technical_correctness": 7.0, "relevance": 7.0,
        "completeness": 7.0, "clarity": 7.0,
        "reasoning": 7.0, "communication": 7.0,
        "strengths": ["Clear"], "missing_points": [], "technical_issues": [],
        "next_action": "CONTINUE", "weakness_topic": "RAG",
    }
    ev = validate_evaluation(data)
    assert ev.overall_score == 7.0


def test_out_of_range_rejected():
    data = {
        "overall_score": 15.0,
        "technical_correctness": 7.0, "relevance": 7.0,
        "completeness": 7.0, "clarity": 7.0,
        "reasoning": 7.0, "communication": 7.0,
        "strengths": [], "missing_points": [], "technical_issues": [],
        "next_action": "CONTINUE", "weakness_topic": "RAG",
    }
    with pytest.raises(Exception):
        validate_evaluation(data)


def test_fallback_short_answer():
    ev = fallback_evaluation("no", "RAG")
    assert ev.overall_score <= 3.0


def test_fallback_long_answer():
    ev = fallback_evaluation("x" * 500, "RAG")
    assert ev.overall_score >= 6.0
