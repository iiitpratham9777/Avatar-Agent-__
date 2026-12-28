from __future__ import annotations
from typing import Optional, Literal
from pydantic import BaseModel, Field


class ProjectContext(BaseModel):
    name: str
    description: str = ""
    technologies: list[str] = Field(default_factory=list)


class UserProfile(BaseModel):
    target_role: Optional[str] = None
    experience_level: Literal["student", "junior", "mid", "senior", "unknown"] = "unknown"
    resume_text: str = ""
    projects: list[ProjectContext] = Field(default_factory=list)
    skills_declared: list[str] = Field(default_factory=list)
    job_description: str = ""


class SkillEstimate(BaseModel):
    """AI coaching estimate, 0.0 - 1.0."""
    skill: str
    score: float = Field(ge=0.0, le=1.0)
    observations: int = 0

    def update(self, delta: float):
        self.score = max(0.0, min(1.0, self.score + delta))
        self.observations += 1
