from app.avatar.events import map_evaluation_to_avatar
from app.models.avatar import AvatarEmotion
from app.models.evaluation import Evaluation


def make_eval(score):
    return Evaluation(
        overall_score=score,
        technical_correctness=score, relevance=score,
        completeness=score, clarity=score, reasoning=score, communication=score,
        strengths=[], missing_points=[], technical_issues=[],
        next_action="CONTINUE", weakness_topic="RAG",
    )


def test_high_score_celebratory():
    assert map_evaluation_to_avatar(make_eval(9.5)) == AvatarEmotion.CELEBRATORY


def test_mid_score_encouraging():
    assert map_evaluation_to_avatar(make_eval(6.5)) == AvatarEmotion.ENCOURAGING


def test_low_score_supportive():
    assert map_evaluation_to_avatar(make_eval(2.0)) == AvatarEmotion.SUPPORTIVE
