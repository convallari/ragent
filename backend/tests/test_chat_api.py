from fastapi.testclient import TestClient

from backend.main import app


def test_chat_sync_returns_grounded_answer():
    client = TestClient(app)

    response = client.post(
        "/api/v1/chat/sync",
        json={"question": "半导体行业有哪些风险？", "preferences": {}},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["session_id"]
    assert "[来源:" in payload["answer"]
    assert payload["citations"]


def test_feedback_is_accepted():
    client = TestClient(app)

    response = client.post(
        "/api/v1/evaluation/feedback",
        json={"session_id": "demo", "rating": "useful", "comment": "ok"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
