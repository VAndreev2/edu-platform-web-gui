from pydantic import BaseModel
from typing import List, Optional
from pydantic import BaseModel, HttpUrl
from typing import List, Literal, Optional


class MonthPlan(BaseModel):
    month: int
    focus: str
    result: str

class EducationPlan(BaseModel):
    recommended_path: str = ""
    recommended_description: str = ""
    plan: List[MonthPlan]
    expected_outcome: str
    risks_and_tips: str

class Resources(BaseModel):
    title: str
    link: Optional[str] = None
    level: str

# --- Список курсов ---
class CourseList(BaseModel):
    recommended_resources: List[Resources]

class Task(BaseModel):
    title: str
    duration_minutes: int
    description: List[str]

class StateAssessment(BaseModel):
    difficulty: int  # 0–10
    interest: int    # 0–10
    comment: str     # 2 слова

class WarningBlock(BaseModel):
    message: str

class ProgressData(BaseModel):
    grade: str
    tasks: List[Task]
    state_assessment: StateAssessment
    warning: WarningBlock