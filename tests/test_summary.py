from app.tools.summary import build_summary
from app.state.models import SessionState, QuestionRecord
from app.models.user import SkillEstimate
from app.models.evaluation import Evaluation


def make_eval(score, missing=None):
    return Evaluation(
        overall_score=score,
        technical_correctness=score, relevance=score,
        completeness=score, clarity=score, reasoning=score, communication=score,
        strengths=["Good"], missing_points=missing or [],
        technical_issues=[], next_action="CONTINUE", weakness_topic="RAG",
    )


def test_summary_identifies_weak_areas():
    s = SessionState(session_id="sum")
    s.skills["RAG"] = SkillEstimate(skill="RAG", score=0.8)
    s.skills["System Design"] = SkillEstimate(skill="System Design", score=0.3)
    summary = build_summary(s)
    assert "System Design" in summary.weak_areas


def test_summary_repeated_mistakes():
    s = SessionState(session_id="sum2")
    s.skills["RAG"] = SkillEstimate(skill="RAG", score=0.5)

    for i in range(3):
        q = QuestionRecord(
            id=str(i), topic="RAG", text="q", difficulty=5,
            evaluation=make_eval(4.0, missing=["forgot reranking"]),
        )
        s.question_history.append(q)

    summary = build_summary(s)
    assert any("reranking" in m for m in summary.repeated_mistakes)
