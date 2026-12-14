import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ThesisCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    student_name: str = Field(min_length=1, max_length=150)
    group_name: str = Field(min_length=1, max_length=20)
    supervisor_name: str = Field(min_length=1, max_length=150)
    page_count: int = Field(gt=0)
    originality: int = Field(ge=0, le=100)
    comment: str | None = None


class ActionRequest(BaseModel):
    comment: str | None = None
    title: str | None = Field(default=None, min_length=1, max_length=300)
    page_count: int | None = Field(default=None, gt=0)
    originality: int | None = Field(default=None, ge=0, le=100)
    norm_control_passed: bool | None = None
    review_grade: int | None = Field(default=None, ge=2, le=5)


class ThesisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    number: str
    status: str
    created_at: datetime
    updated_at: datetime
    title: str
    student_name: str
    group_name: str
    supervisor_name: str
    page_count: int
    originality: int
    norm_control_passed: bool | None
    review_grade: int | None


class ThesisList(BaseModel):
    items: list[ThesisOut]
    total: int


class ActionsOut(BaseModel):
    status: str
    actions: list[str]


class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime
