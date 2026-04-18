"""Ahmed Math Academy — core domain package.

All business logic. Framework-agnostic (no Flask imports).
"""

__version__ = "0.2.0"

from ahmed_math.parent import Parent
from ahmed_math.parent_view import ParentView, load_parent_view
from ahmed_math.student import Student
from ahmed_math.question import Question, Choice
from ahmed_math.concept import Concept
from ahmed_math.attempt import Attempt
from ahmed_math.progress.mastery import ConceptMastery
from ahmed_math.tiers import Tier, TIERS

__all__ = [
    "Parent",
    "ParentView",
    "load_parent_view",
    "Student",
    "Question",
    "Choice",
    "Concept",
    "Attempt",
    "ConceptMastery",
    "Tier",
    "TIERS",
]
