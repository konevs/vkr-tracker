import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
URL = "/api/v1/theses"


def headers(role, actor="test.user"):
    return {"X-Role": role, "X-Actor": actor}


def create_thesis(page_count=60, originality=85):
    body = {
        "title": "Разработка системы учёта ВКР",
        "student_name": "Иванов Иван",
        "group_name": "ФБИ-34",
        "supervisor_name": "Петров П. П.",
        "page_count": page_count,
        "originality": originality,
    }
    response = client.post(URL, json=body, headers=headers("student"))
    assert response.status_code == 201
    return response.json()


def act(thesis_id, action, role, **body):
    return client.post(f"{URL}/{thesis_id}/actions/{action}", json=body, headers=headers(role))


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_create_thesis():
    thesis = create_thesis()
    assert thesis["status"] == "draft"
    assert thesis["number"].startswith("VKR-")

    history = client.get(f"{URL}/{thesis['id']}/history").json()
    assert len(history) == 1
    assert history[0]["action"] == "create"
    assert history[0]["from_status"] is None


def test_submit_action():
    thesis = create_thesis()
    response = act(thesis["id"], "submit", "student", comment="Работа готова")
    assert response.status_code == 200
    assert response.json()["status"] == "on_supervisor_review"


def test_action_not_allowed_in_state():
    thesis = create_thesis()
    response = act(thesis["id"], "approve", "supervisor")
    assert response.status_code == 409
    assert response.json()["error"] == "invalid_state"


def test_role_without_permission():
    thesis = create_thesis()
    response = act(thesis["id"], "submit", "reviewer")
    assert response.status_code == 403
    assert response.json()["error"] == "forbidden"


def test_condition_failed():
    thesis = create_thesis(page_count=30)
    response = act(thesis["id"], "submit", "student")
    assert response.status_code == 422
    assert response.json()["error"] == "condition_failed"


def test_not_found():
    response = client.get(f"{URL}/{uuid.uuid4()}")
    assert response.status_code == 404
    assert set(response.json()) == {"error", "detail"}


@pytest.mark.parametrize("passed, grade, final", [(True, 5, "admitted"), (False, 4, "not_admitted")])
def test_full_process(passed, grade, final):
    thesis_id = create_thesis()["id"]
    assert act(thesis_id, "submit", "student").status_code == 200
    assert act(thesis_id, "approve", "supervisor").json()["status"] == "on_examination"
    assert act(thesis_id, "check_format", "norm_controller", norm_control_passed=passed).status_code == 200
    assert act(thesis_id, "submit_review", "reviewer", review_grade=grade).status_code == 200

    action = "admit" if final == "admitted" else "reject"
    response = act(thesis_id, action, "system")
    assert response.json()["status"] == final
    assert len(client.get(f"{URL}/{thesis_id}/history").json()) == 6


def test_list_filter_by_status():
    thesis_id = create_thesis()["id"]
    assert act(thesis_id, "withdraw", "student").status_code == 200

    response = client.get(URL, params={"status": "withdrawn", "limit": 100})
    assert response.status_code == 200
    items = {item["id"]: item for item in response.json()["items"]}
    assert items[thesis_id]["status"] == "withdrawn"
