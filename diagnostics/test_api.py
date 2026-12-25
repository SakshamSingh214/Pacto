
from fastapi.testclient import TestClient
from api.routes.organization import app
client = TestClient(app)
def test_existing_submission():
    response = client.get("/app/find/7/6")

    assert response.status_code == 200
    body = response.json()
    assert body["respondent_id"] == 7
    assert body["data"]["email"] == "alex.updated@example.com"


def test_missing_submission():
    response = client.get("/app/find/7/999999")

    assert response.status_code == 404


def test_submission_status():
    response = client.get("/app/status/7/6")

    assert response.status_code == 200
    assert response.json()["status"] == "SUBMISSION_UPDATED"


if __name__ == "__main__":
    test_existing_submission()
    test_missing_submission()
    test_submission_status()
    print("API read tests passed.")
