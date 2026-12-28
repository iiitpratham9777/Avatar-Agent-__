from app.tools.skills import (
    ensure_skills, update_skill_from_evaluation, classify_topic,
)
from app.models.user import SkillEstimate
from app.models.evaluation import Evaluation


def make_eval(score):
    return Evaluation(
        overall_score=score,
        technical_correctness=score, relevance=score,
        completeness=score, clarity=score, reasoning=score, communication=score,
        strengths=[], missing_points=[], technical_issues=[],
        next_action="CONTINUE", weakness_topic="RAG",
    )


def test_ensure_skills_creates_defaults():
    skills = {}
    ensure_skills(skills, ["RAG", "Agents"])
    assert "RAG" in skills and "Agents" in skills


def test_update_skill_bounded_increase():
    skills = {}
    ensure_skills(skills, ["RAG"])
    before = skills["RAG"].score
    delta = update_skill_from_evaluation(skills, "RAG", make_eval(9.0))
    assert 0 < delta <= 0.12
    assert skills["RAG"].score > before


def test_update_skill_bounded_decrease():
    skills = {}
    ensure_skills(skills, ["RAG"])
    skills["RAG"].score = 0.7
    delta = update_skill_from_evaluation(skills, "RAG", make_eval(2.0))
    assert delta < 0
    assert skills["RAG"].score >= 0.0


def test_classify_weak():
    assert classify_topic(make_eval(3.0)) == "weak"


def test_classify_strong():
    assert classify_topic(make_eval(9.0)) == "strong"


def test_classify_neutral():
    assert classify_topic(make_eval(6.0)) == "neutral"
