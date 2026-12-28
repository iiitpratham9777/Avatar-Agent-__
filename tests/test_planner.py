from app.tools.planning import build_plan
from app.state.models import SessionState
from app.models.user import SkillEstimate


def test_plan_respects_total_minutes():
    s = SessionState(session_id="t")
    s.user.target_role = "AI Engineer"
    for k in ["LLMs", "RAG", "Agents", "System Design", "Project Explanation"]:
        s.skills[k] = SkillEstimate(skill=k, score=0.4)

    plan = build_plan(s, 20)
    assert plan.total_minutes == 20
    total = sum(i.minutes for i in plan.items)
    assert total == 20


def test_plan_prioritizes_weakest():
    s = SessionState(session_id="t")
    s.user.target_role = "AI Engineer"
    for k in ["LLMs", "RAG", "Agents", "System Design", "Project Explanation"]:
        s.skills[k] = SkillEstimate(skill=k, score=0.8)
    s.skills["System Design"].score = 0.1

    plan = build_plan(s, 20)
    assert plan.items[0].topic == "System Design"
