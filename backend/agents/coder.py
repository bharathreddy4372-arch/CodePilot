import logging
from typing import Dict, List
from ..services.llm_service import llm_service, LLMUnavailableError

logger = logging.getLogger("CodePilot.Coder")


class CodingAgent:
    """
    Coding Agent: Generates multi-file code architectures, creates new source files, and
    updates existing codebase logic. Uses the configured LLM when available (grounded in the
    actual existing files, so it can genuinely patch a project rather than only ever
    regenerating from scratch); falls back to fixed scaffolds when no provider is configured.
    """
    def generate_files(self, prompt: str, existing_files: List[Dict[str, str]],
                        language: str = "python", framework: str = "") -> Dict[str, str]:
        try:
            return self._llm_generate(prompt, existing_files, language, framework)
        except LLMUnavailableError:
            logger.info("Coder: no LLM configured, using template fallback")
        except Exception as e:
            logger.warning(f"Coder: LLM generation failed ({e}), using template fallback")
        return self._heuristic_generate(prompt)

    def _llm_generate(self, prompt: str, existing_files: List[Dict[str, str]],
                       language: str, framework: str) -> Dict[str, str]:
        existing_blob = "\n\n".join(
            f"--- {f['path']} ---\n{f['content'][:4000]}" for f in existing_files
        ) or "(no existing files — new project)"
        system_prompt = (
            "You are the Coder agent in CodePilot AI, an autonomous software engineer. "
            f"Target language: {language}, framework: {framework or 'unspecified'}. "
            "Given a task prompt and the current project files, write or update the files needed to satisfy the "
            "task. Always include appropriate test files and a dependency manifest appropriate for the language "
            "(requirements.txt / package.json / go.mod / Cargo.toml / pom.xml / composer.json / Gemfile / "
            "*.csproj as applicable), and a Dockerfile if one doesn't already exist. "
            'Respond with ONLY JSON: {"files": {"path/to/file": "full file content"}}. '
            "Only include files that are new or changed. Never truncate file content."
        )
        user_prompt = f"Task: {prompt}\n\nExisting project files:\n{existing_blob}"
        result = llm_service.query_json(system_prompt, user_prompt)
        files = result.get("files")
        if not isinstance(files, dict) or not files:
            raise LLMUnavailableError("Coder LLM response missing 'files'")
        return {path: content for path, content in files.items() if isinstance(content, str)}

    def _heuristic_generate(self, prompt: str) -> Dict[str, str]:
        prompt_lower = prompt.lower()
        generated = {}

        if "fastapi" in prompt_lower or "jwt" in prompt_lower or "todo" in prompt_lower:
            generated["main.py"] = '''from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
import jwt
import datetime

app = FastAPI(title="CodePilot Generated FastAPI Service", version="1.0.0")

SECRET_KEY = "codepilot_super_secret_key"
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class TodoItem(BaseModel):
    id: int
    title: str
    completed: bool = False

todos_db = [
    {"id": 1, "title": "Build CodePilot Autonomous System", "completed": True},
    {"id": 2, "title": "Deploy Docker Container", "completed": False}
]

@app.get("/")
def read_root():
    return {"status": "ok", "system": "CodePilot AI", "service": "FastAPI Todo API"}

@app.get("/todos")
def get_todos():
    return todos_db

@app.post("/todos", status_code=201)
def create_todo(todo: TodoItem):
    todos_db.append(todo.dict())
    return todo

@app.get("/health")
def health_check():
    return {"health": "healthy", "timestamp": str(datetime.datetime.utcnow())}
'''
            generated["test_main.py"] = '''from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_get_todos():
    response = client.get("/todos")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_create_todo():
    new_todo = {"id": 3, "title": "Autonomous Verification Test", "completed": False}
    response = client.post("/todos", json=new_todo)
    assert response.status_code == 201
    assert response.json()["title"] == "Autonomous Verification Test"
'''
            generated["requirements.txt"] = '''fastapi>=0.110.0
uvicorn>=0.28.0
pydantic>=2.6.0
PyJWT>=2.8.0
pytest>=8.0.0
httpx>=0.27.0
'''
            generated["Dockerfile"] = '''FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
'''
        elif "express" in prompt_lower or "node" in prompt_lower or "npm" in prompt_lower:
            generated["server.js"] = '''const express = require('express');
const app = express();
app.use(express.json());

let items = [
    { id: 1, name: 'Initial CodePilot Task', status: 'completed' }
];

app.get('/api/items', (req, res) => {
    res.json(items);
});

app.post('/api/items', (req, res) => {
    const item = { id: items.length + 1, name: req.body.name || 'New Item', status: 'pending' };
    items.push(item);
    res.status(201).json(item);
});

if (process.env.NODE_ENV !== 'test') {
    const PORT = process.env.PORT || 3000;
    app.listen(PORT, () => console.log(`Server listening on ${PORT}`));
}

module.exports = app;
'''
            generated["package.json"] = '''{
  "name": "codepilot-express-app",
  "version": "1.0.0",
  "main": "server.js",
  "scripts": {
    "start": "node server.js",
    "test": "node test.js"
  },
  "dependencies": {
    "express": "^4.19.2"
  }
}
'''
            generated["test.js"] = '''const app = require('./server');
const assert = require('assert');

console.log("Testing Express server export...");
assert.strictEqual(typeof app, 'function');
console.log("Test passed successfully!");
'''
        else:
            generated["app.py"] = f'''# Generated by CodePilot AI for task: {prompt}
import sys
import json

def process_task():
    data = {{
        "task": "{prompt}",
        "status": "completed",
        "engine": "CodePilot AI Autonomous Agent"
    }}
    print(f"Executing task logic: {{data['task']}}")
    return data

if __name__ == "__main__":
    result = process_task()
    print("Result:", json.dumps(result))
'''
            generated["test_app.py"] = '''import pytest
from app import process_task

def test_process_task():
    res = process_task()
    assert res["status"] == "completed"
    assert "engine" in res
'''
            generated["requirements.txt"] = '''pytest>=8.0.0
'''

        return generated

coding_agent = CodingAgent()
