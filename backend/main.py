import os
import sys
import asyncio
import datetime
import logging
from typing import List

logger = logging.getLogger("CodePilot.Main")

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect, Response, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db, init_db, SessionLocal
from . import models, schemas
from .services.file_manager import file_manager
from .services.project_templates import TEMPLATES
from .services.project_importer import project_importer
from .services.llm_service import llm_service
from .services import events
from .sandbox.docker_runner import sandbox_runner
from .agents.orchestrator import orchestrator
from .agents.git_agent import git_agent
from .agents.explainer import explainer_agent
from .tasks import run_task_async  # importing this also registers the Redis event publisher

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend API for CodePilot AI Autonomous Software Engineer System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    init_db()
    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.id == "user_default").first()
        if not user:
            user = models.User(id="user_default", name="Developer", email="developer@codepilot.ai", plan="Enterprise")
            db.add(user)
            db.commit()

        proj_count = db.query(models.Project).count()
        if proj_count == 0:
            tmpl = TEMPLATES["fastapi_jwt"]
            proj_id = "proj_demo_fastapi"
            new_proj = models.Project(
                id=proj_id,
                user_id="user_default",
                name=tmpl["name"],
                description=tmpl["description"],
                language=tmpl["language"],
                framework=tmpl["framework"]
            )
            db.add(new_proj)
            db.commit()

            for path, content in tmpl["files"].items():
                file_manager.update_project_file(db, proj_id, path, content)

    finally:
        db.close()

# ----------------- WebSocket Real-Time Stream Manager -----------------
# Two delivery paths run side by side so live updates work whether a task executed in-process
# (BackgroundTasks fallback — no Celery/Redis available) or in a separate Celery worker
# (Redis pub/sub, the primary path once docker-compose is up):
#   1. ConnectionManager + orchestrator listener: same-process broadcast (works when the
#      orchestrator ran in this API process).
#   2. events.subscribe_task_events: subscribes to the per-task Redis channel that the
#      Celery worker publishes to (see backend/tasks.py + backend/services/events.py).
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, List[WebSocket]] = {}

    async def connect(self, task_id: str, websocket: WebSocket):
        await websocket.accept()
        if task_id not in self.active_connections:
            self.active_connections[task_id] = []
        self.active_connections[task_id].append(websocket)

    def disconnect(self, task_id: str, websocket: WebSocket):
        if task_id in self.active_connections:
            if websocket in self.active_connections[task_id]:
                self.active_connections[task_id].remove(websocket)
            if not self.active_connections[task_id]:
                del self.active_connections[task_id]

    async def broadcast(self, task_id: str, message: dict):
        if task_id in self.active_connections:
            for connection in self.active_connections[task_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass

ws_manager = ConnectionManager()

def ws_event_broadcaster(payload: dict):
    task_id = payload.get("data", {}).get("task_id")
    if task_id:
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.run_coroutine_threadsafe(ws_manager.broadcast(task_id, payload), loop)
        except Exception:
            pass

orchestrator.register_listener(ws_event_broadcaster)

async def _relay_redis_events(task_id: str, websocket: WebSocket):
    try:
        async for payload in events.subscribe_task_events(task_id):
            try:
                await websocket.send_json(payload)
            except Exception:
                break
    except Exception as e:
        logger.debug(f"Redis event relay unavailable for task {task_id}: {e}")

@app.websocket("/ws/tasks/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await ws_manager.connect(task_id, websocket)
    redis_relay = asyncio.create_task(_relay_redis_events(task_id, websocket))
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        ws_manager.disconnect(task_id, websocket)
        redis_relay.cancel()
        try:
            await redis_relay
        except Exception:
            pass

# ----------------- Templates Endpoint -----------------
@app.get("/api/templates")
def list_templates():
    return [
        {
            "key": k,
            "name": v["name"],
            "description": v["description"],
            "language": v["language"],
            "framework": v["framework"]
        } for k, v in TEMPLATES.items()
    ]

# ----------------- Projects API -----------------
@app.get("/api/projects", response_model=List[schemas.ProjectResponse])
def get_projects(db: Session = Depends(get_db)):
    return db.query(models.Project).order_by(models.Project.updated_at.desc()).all()

@app.post("/api/projects", response_model=schemas.ProjectResponse)
def create_project(payload: dict, db: Session = Depends(get_db)):
    name = payload.get("name", "New CodePilot Project")
    description = payload.get("description", "Autonomous AI repository")
    language = payload.get("language", "python")
    framework = payload.get("framework", "fastapi")
    template_key = payload.get("template_key")

    proj_id = f"proj_{int(datetime.datetime.utcnow().timestamp()*1000)}"
    new_proj = models.Project(
        id=proj_id,
        user_id="user_default",
        name=name,
        description=description,
        language=language,
        framework=framework
    )
    db.add(new_proj)
    db.commit()
    db.refresh(new_proj)

    if template_key and template_key in TEMPLATES:
        tmpl_files = TEMPLATES[template_key]["files"]
        for p, c in tmpl_files.items():
            file_manager.update_project_file(db, proj_id, p, c)
    else:
        file_manager.update_project_file(db, proj_id, "main.py", f"# CodePilot AI Project: {name}\n\ndef main():\n    print('Hello from CodePilot AI!')\n\nif __name__ == '__main__':\n    main()\n")
        file_manager.update_project_file(db, proj_id, "README.md", f"# {name}\n\n{description}\n")

    return new_proj

@app.get("/api/projects/{project_id}")
def get_project_detail(project_id: str, db: Session = Depends(get_db)):
    proj = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    files = db.query(models.ProjectFile).filter(models.ProjectFile.project_id == project_id).all()
    tasks = db.query(models.Task).filter(models.Task.project_id == project_id).order_by(models.Task.created_at.desc()).all()
    tree = file_manager.get_project_file_tree(project_id)

    return {
        "project": schemas.ProjectResponse.model_validate(proj),
        "files": [schemas.FileResponse.model_validate(f) for f in files],
        "tasks": [schemas.TaskResponse.model_validate(t) for t in tasks],
        "tree": tree
    }

@app.get("/api/projects/{project_id}/export")
def export_project_zip(project_id: str):
    zip_bytes = file_manager.generate_zip(project_id)
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=codepilot_project_{project_id}.zip"}
    )

# ----------------- Project Files API -----------------
@app.post("/api/projects/{project_id}/files", response_model=schemas.FileResponse)
def save_project_file(project_id: str, payload: schemas.FileCreate, db: Session = Depends(get_db)):
    proj = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    file_rec = file_manager.update_project_file(db, project_id, payload.path, payload.content, payload.language)
    return file_rec

@app.delete("/api/projects/{project_id}/files")
def delete_project_file(project_id: str, path: str, db: Session = Depends(get_db)):
    file_rec = db.query(models.ProjectFile).filter(
        models.ProjectFile.project_id == project_id,
        models.ProjectFile.path == path
    ).first()
    if file_rec:
        db.delete(file_rec)
        db.commit()

    proj_dir = os.path.join(settings.WORKSPACES_DIR, project_id)
    disk_path = os.path.join(proj_dir, path)
    if os.path.exists(disk_path):
        os.remove(disk_path)

    return {"message": f"File {path} deleted"}

# ----------------- Tasks API -----------------
def background_task_runner(task_id: str):
    """In-process fallback used when the Celery broker (Redis) isn't reachable — keeps the
    app fully usable in local dev without any extra infrastructure running."""
    db = SessionLocal()
    try:
        orchestrator.run_task(db, task_id)
    except Exception as e:
        logger.error(f"Background task execution failed: {e}")
    finally:
        db.close()

@app.post("/api/tasks", response_model=schemas.TaskResponse)
def create_task(payload: schemas.TaskCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    proj = db.query(models.Project).filter(models.Project.id == payload.project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    task_id = f"task_{int(datetime.datetime.utcnow().timestamp()*1000)}"
    new_task = models.Task(
        id=task_id,
        project_id=payload.project_id,
        prompt=payload.prompt,
        status="pending",
        current_agent="Planner",
        attempts=0
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    if events.is_redis_reachable():
        try:
            run_task_async.delay(task_id)
        except Exception as e:
            logger.warning(f"Celery dispatch failed ({e}); running task in-process instead.")
            background_tasks.add_task(background_task_runner, task_id)
    else:
        # Redis unreachable — skip straight to the fallback rather than letting Celery's own
        # connection retry logic hang the request (it does not fail fast on a dead broker).
        background_tasks.add_task(background_task_runner, task_id)

    return new_task

@app.get("/api/tasks/{task_id}")
def get_task_detail(task_id: str, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    logs = db.query(models.AgentLog).filter(models.AgentLog.task_id == task_id).order_by(models.AgentLog.created_at.asc()).all()
    executions = db.query(models.TaskExecution).filter(models.TaskExecution.task_id == task_id).order_by(models.TaskExecution.created_at.asc()).all()

    return {
        "task": schemas.TaskResponse.model_validate(task),
        "logs": [schemas.AgentLogResponse.model_validate(l) for l in logs],
        "executions": [schemas.ExecutionResponse.model_validate(e) for e in executions]
    }

# ----------------- Direct Sandbox API -----------------
@app.post("/api/sandbox/execute", response_model=schemas.ExecutionResponse)
def execute_sandbox_command(payload: schemas.ExecutionRequest, db: Session = Depends(get_db)):
    language = "python"
    if payload.project_id:
        proj = db.query(models.Project).filter(models.Project.id == payload.project_id).first()
        if proj and proj.language:
            language = proj.language

    res = sandbox_runner.execute_command(payload.project_id, payload.command, payload.timeout, language=language)
    exec_id = f"exec_{int(datetime.datetime.utcnow().timestamp()*1000)}"

    if payload.task_id:
        task_exec = models.TaskExecution(
            id=exec_id,
            task_id=payload.task_id,
            command=payload.command,
            stdout=res["stdout"],
            stderr=res["stderr"],
            exit_code=res["exit_code"],
            execution_time_ms=res["execution_time_ms"]
        )
        db.add(task_exec)
        db.commit()

    return schemas.ExecutionResponse(
        id=exec_id,
        command=payload.command,
        stdout=res["stdout"],
        stderr=res["stderr"],
        exit_code=res["exit_code"],
        execution_time_ms=res["execution_time_ms"],
        created_at=datetime.datetime.utcnow()
    )

# ----------------- Project Zip Upload & Import -----------------
@app.post("/api/projects/upload-zip", response_model=schemas.ProjectResponse)
async def upload_project_zip(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip files are supported")
    contents = await file.read()
    try:
        proj = project_importer.import_zip(db, contents, project_name=file.filename.replace(".zip", ""))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return proj

# ----------------- Code Explainer API -----------------
@app.get("/api/projects/{project_id}/explain")
def explain_project_codebase(project_id: str, db: Session = Depends(get_db)):
    proj = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    files = db.query(models.ProjectFile).filter(models.ProjectFile.project_id == project_id).all()
    files_data = [{"path": f.path, "content": f.content} for f in files]

    return explainer_agent.explain_codebase(proj.name, files_data, proj.language or "python")

# ----------------- Git Integration API -----------------
@app.get("/api/projects/{project_id}/git/status")
def get_git_status(project_id: str):
    return git_agent.status(project_id)

@app.get("/api/projects/{project_id}/git/log")
def get_git_log(project_id: str, limit: int = 10):
    return git_agent.log(project_id, limit)

@app.post("/api/projects/{project_id}/git/commit")
def create_git_commit(project_id: str, payload: dict):
    message = payload.get("message", "Auto-commit by CodePilot AI")
    return git_agent.commit(project_id, message)

# ----------------- Settings & LLM Config API -----------------
@app.get("/api/settings")
def get_settings():
    active_key = settings.ANTHROPIC_API_KEY or settings.OPENAI_API_KEY
    masked_key = f"{active_key[:5]}...{active_key[-4:]}" if active_key else ""
    return {
        "provider": llm_service.provider,
        "api_key_masked": masked_key,
        "model": settings.ANTHROPIC_MODEL if llm_service.provider == "anthropic" else settings.OPENAI_MODEL
    }

@app.post("/api/settings")
def update_settings(payload: dict):
    provider = payload.get("provider", "openai")
    api_key = payload.get("api_key", "").strip()
    model = payload.get("model", "")

    llm_service.update_config(provider, api_key, model)
    return {
        "message": "Settings updated successfully",
        "provider": provider,
        "model": model,
        "api_key_configured": bool(api_key)
    }

# ----------------- Sandbox Status Telemetry API -----------------
@app.get("/api/sandbox/status")
def get_sandbox_status():
    return sandbox_runner.get_status()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host=settings.HOST, port=settings.PORT, reload=True)
