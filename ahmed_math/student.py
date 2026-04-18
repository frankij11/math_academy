"""Student = the learner. Belongs to a Parent. Has interests (for question personalization)."""

from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# Known interest tags — matches interest_tags in seed questions.json.
# Keeping this here so the UI can render a finite set of choices.
INTEREST_TAGS = (
    "animals", "sports", "food", "nature", "money",
    "space", "video_games", "art", "music", "travel",
)

AVATAR_COLORS = (
    "teal", "coral", "lavender", "amber", "mint", "sky",
)


class Student(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    parent_id: str                              # FK -> parents.id
    display_name: str
    grade_level: int = Field(ge=1, le=12)
    interests: list[str] = Field(default_factory=list)
    avatar_color: str = "teal"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # ---------- Loading / creation ----------

    @classmethod
    def load_by_id(cls, repo, student_id: str) -> Optional["Student"]:
        data = repo.get_by_id(student_id)
        return cls.model_validate(data) if data else None

    @classmethod
    def list_for_parent(cls, repo, parent_id: str) -> list["Student"]:
        rows = repo.query_by_field("parent_id", parent_id)
        return [cls.model_validate(r) for r in rows]

    @classmethod
    def create_new(
        cls,
        repo,
        *,
        parent_id: str,
        display_name: str,
        grade_level: int,
        interests: Optional[list[str]] = None,
        avatar_color: str = "teal",
    ) -> "Student":
        student = cls(
            parent_id=parent_id,
            display_name=display_name,
            grade_level=grade_level,
            interests=interests or [],
            avatar_color=avatar_color,
        )
        student.save(repo)
        return student

    # ---------- Business logic ----------

    def set_interests(self, interests: list[str]) -> None:
        """Filter to known tags to prevent junk data."""
        self.interests = [t for t in interests if t in INTEREST_TAGS]

    def belongs_to(self, parent_id: str) -> bool:
        return self.parent_id == parent_id

    # ---------- Persistence ----------

    def save(self, repo) -> None:
        repo.save(self.id, self.model_dump(mode="json"))

    def delete(self, repo) -> None:
        repo.delete(self.id)

    def to_dict(self) -> dict:
        return self.model_dump(mode="json")
