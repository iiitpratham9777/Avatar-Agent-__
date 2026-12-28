from app.tools.questions import select_next_topic, choose_difficulty
from app.state.models import SessionState
from app.models.user import SkillEstimate


def make_state_with_skills(skills: dict) -> SessionState:
    s = SessionState(session_id="t")
    for k, v in skills.items():
        s.skills[k] = SkillEstimate(skill=k, score=v)
    return s


def test_selects_weakest_topic():
    s = make_state_with_skills({"RAG": 0.9, "System Design": 0.2, "Agents": 0.5})
    topic = select_next_topic(s)
    assert topic == "System Design"


def test_avoids_recent_topics():
    s = make_state_with_skills({"RAG": 0.9, "System Design": 0.2, "Agents": 0.5})
    s.asked_topics = ["System Design"]
    topic = select_next_topic(s)
    assert topic != "System Design"


def test_difficulty_adapts():
    assert choose_difficulty(0.2) == 3
    assert choose_difficulty(0.5) == 5
    assert choose_difficulty(0.7) == 7
    assert choose_difficulty(0.9) == 9
