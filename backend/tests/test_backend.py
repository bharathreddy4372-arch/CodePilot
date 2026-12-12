import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import init_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    init_db()

def test_read_templates():
    response = client.get("/api/templates")
    assert response.status_code == 200
    templates = response.json()
    assert len(templates) >= 2
    assert any(t["key"] == "fastapi_jwt" for t in templates)

def test_create_and_get_project():
    response = client.post("/api/projects", json={
        "name": "Test Autonomous App",
        "description": "Integration testing project",
        "template_key": "fastapi_jwt"
    })
    assert response.status_code == 200
    proj_data = response.json()
    proj_id = proj_data["id"]

    detail_resp = client.get(f"/api/projects/{proj_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert len(detail["files"]) > 0
    assert any(f["path"] == "main.py" for f in detail["files"])

def test_sandbox_execution():
    proj_resp = client.post("/api/projects", json={"name": "Sandbox Test Project"})
    proj_id = proj_resp.json()["id"]

    exec_resp = client.post("/api/sandbox/execute", json={
        "project_id": proj_id,
        "command": "python -c \"print('Hello from CodePilot Sandbox!')\""
    })
    assert exec_resp.status_code == 200
    res = exec_resp.json()
    assert res["exit_code"] == 0
    assert "Hello from CodePilot Sandbox!" in res["stdout"]

def test_autonomous_task_trigger():
    proj_resp = client.post("/api/projects", json={"name": "Autonomous Task Project"})
    proj_id = proj_resp.json()["id"]

    task_resp = client.post("/api/tasks", json={
        "project_id": proj_id,
        "prompt": "Build FastAPI REST API with JWT authentication, write unit tests, dockerize it."
    })
    assert task_resp.status_code == 200
    task_data = task_resp.json()
    assert task_data["status"] == "pending"
