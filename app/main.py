import uuid
from datetime import datetime

from fastapi import Depends, FastAPI, Header, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.db import get_session
from app.models import STATUSES, Thesis, ThesisHistory, number_seq
from app.schemas import ActionRequest, ActionsOut, HistoryOut, ThesisCreate, ThesisList, ThesisOut
from app.states import ROLE_ACTIONS, ConditionError, get_state

app = FastAPI(title="Учёт ВКР")
PREFIX = "/api/v1/theses"


class ApiError(Exception):
    def __init__(self, status_code, error, detail):
        self.status_code = status_code
        self.error = error
        self.detail = detail


def error_response(status_code, error, detail):
    return JSONResponse(status_code=status_code, content={"error": error, "detail": detail})


@app.exception_handler(ApiError)
def api_error_handler(request, exc):
    return error_response(exc.status_code, exc.error, exc.detail)


@app.exception_handler(RequestValidationError)
def validation_error_handler(request, exc):
    detail = "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors())
    return error_response(422, "validation_error", detail)


@app.exception_handler(HTTPException)
def http_error_handler(request, exc):
    return error_response(exc.status_code, "http_error", str(exc.detail))


def load_thesis(session, thesis_id, lock=False):
    query = select(Thesis).where(Thesis.id == thesis_id)
    if lock:
        query = query.with_for_update()
    thesis = session.scalars(query).first()
    if thesis is None:
        raise ApiError(404, "not_found", f"Выпускная работа {thesis_id} не найдена")
    return thesis


def add_history(session, thesis, action, from_status, role, actor, comment):
    session.add(ThesisHistory(
        thesis_id=thesis.id, action=action, from_status=from_status, to_status=thesis.status,
        actor_role=role, actor=actor, comment=comment,
    ))


@app.post(PREFIX, status_code=201, response_model=ThesisOut)
def create_thesis(
    data: ThesisCreate,
    role: str = Header(alias="X-Role"),
    actor: str = Header(alias="X-Actor"),
    session: Session = Depends(get_session),
):
    if role != "student":
        raise ApiError(403, "forbidden", "Создать выпускную работу может только роль student")
    number = f"VKR-{session.scalar(number_seq.next_value()):05d}"
    thesis = Thesis(number=number, status="draft", **data.model_dump(exclude={"comment"}))
    session.add(thesis)
    session.flush()
    add_history(session, thesis, "create", None, role, actor, data.comment)
    session.commit()
    session.refresh(thesis)
    return thesis


@app.get(PREFIX + "/{thesis_id}", response_model=ThesisOut)
def get_thesis(thesis_id: uuid.UUID, session: Session = Depends(get_session)):
    return load_thesis(session, thesis_id)


@app.get(PREFIX, response_model=ThesisList)
def list_theses(
    status: list[str] | None = Query(None),
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    student_name: str | None = None,
    supervisor_name: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    conditions = []
    if status:
        unknown = set(status) - set(STATUSES)
        if unknown:
            raise ApiError(422, "validation_error", f"Неизвестный статус: {', '.join(sorted(unknown))}")
        conditions.append(Thesis.status.in_(status))
    if created_from:
        conditions.append(Thesis.created_at >= created_from)
    if created_to:
        conditions.append(Thesis.created_at <= created_to)
    if student_name:
        conditions.append(Thesis.student_name.ilike(f"%{student_name}%"))
    if supervisor_name:
        conditions.append(Thesis.supervisor_name.ilike(f"%{supervisor_name}%"))

    total = session.scalar(select(func.count()).select_from(Thesis).where(*conditions))
    items = session.scalars(
        select(Thesis).where(*conditions).order_by(Thesis.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return {"items": items, "total": total}


@app.get(PREFIX + "/{thesis_id}/actions", response_model=ActionsOut)
def available_actions(
    thesis_id: uuid.UUID,
    role: str = Header(alias="X-Role"),
    session: Session = Depends(get_session),
):
    thesis = load_thesis(session, thesis_id)
    state = get_state(thesis.status)
    actions = [action for action, action_role in state.actions.items() if action_role == role]
    return {"status": thesis.status, "actions": actions}


@app.post(PREFIX + "/{thesis_id}/actions/{action}", response_model=ThesisOut)
def do_action(
    thesis_id: uuid.UUID,
    action: str,
    data: ActionRequest | None = None,
    role: str = Header(alias="X-Role"),
    actor: str = Header(alias="X-Actor"),
    session: Session = Depends(get_session),
):
    data = data or ActionRequest()
    thesis = load_thesis(session, thesis_id, lock=True)

    if (role, action) not in ROLE_ACTIONS:
        raise ApiError(403, "forbidden", f"Роль {role} не может выполнять действие {action}")
    state = get_state(thesis.status)
    if action not in state.actions:
        raise ApiError(409, "invalid_state", f"Действие {action} недопустимо в состоянии {thesis.status}")

    from_status = thesis.status
    try:
        thesis.status = state.handle(action, thesis, data)
    except ConditionError as exc:
        session.rollback()
        raise ApiError(422, "condition_failed", str(exc))

    add_history(session, thesis, action, from_status, role, actor, data.comment)
    session.commit()
    session.refresh(thesis)
    return thesis


@app.get(PREFIX + "/{thesis_id}/history", response_model=list[HistoryOut])
def thesis_history(thesis_id: uuid.UUID, session: Session = Depends(get_session)):
    load_thesis(session, thesis_id)
    return session.scalars(
        select(ThesisHistory).where(ThesisHistory.thesis_id == thesis_id).order_by(ThesisHistory.id)
    ).all()


@app.get("/health")
def health(session: Session = Depends(get_session)):
    try:
        session.execute(text("SELECT 1"))
    except Exception:
        raise ApiError(503, "db_unavailable", "База данных недоступна")
    return {"status": "ok", "db": "ok"}
