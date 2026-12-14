import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Sequence, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

STATUSES = (
    "draft",
    "on_supervisor_review",
    "revision",
    "on_examination",
    "admitted",
    "not_admitted",
    "expired",
    "withdrawn",
)


class Base(DeclarativeBase):
    pass


number_seq = Sequence("thesis_number_seq", metadata=Base.metadata)


class Thesis(Base):
    __tablename__ = "theses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    number: Mapped[str] = mapped_column(String(20), unique=True)
    status: Mapped[str] = mapped_column(String(30), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    title: Mapped[str] = mapped_column(String(300))
    student_name: Mapped[str] = mapped_column(String(150))
    group_name: Mapped[str] = mapped_column(String(20))
    supervisor_name: Mapped[str] = mapped_column(String(150))
    page_count: Mapped[int]
    originality: Mapped[int]
    norm_control_passed: Mapped[bool | None]
    review_grade: Mapped[int | None]

    __table_args__ = (
        CheckConstraint(f"status IN {STATUSES}", name="ck_theses_status"),
        CheckConstraint("page_count > 0", name="ck_theses_page_count"),
        CheckConstraint("originality BETWEEN 0 AND 100", name="ck_theses_originality"),
        CheckConstraint("review_grade BETWEEN 2 AND 5", name="ck_theses_review_grade"),
    )


class ThesisHistory(Base):
    __tablename__ = "thesis_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    thesis_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("theses.id"), index=True)
    action: Mapped[str] = mapped_column(String(30))
    from_status: Mapped[str | None] = mapped_column(String(30))
    to_status: Mapped[str] = mapped_column(String(30))
    actor_role: Mapped[str] = mapped_column(String(30))
    actor: Mapped[str] = mapped_column(String(150))
    comment: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
