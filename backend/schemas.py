from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    language: str = "python"
    framework: str = "fastapi"

class ProjectCreate(ProjectBase):
    pass

class ProjectResponse(ProjectBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class FileBase(BaseModel):
    path: str
    content: str
    language: Optional[str] = "plaintext"

class FileCreate(FileBase):
    pass

class FileUpdate(BaseModel):
    content: str

class FileResponse(FileBase):
    id: str
    project_id: str
    version: int
    updated_at: datetime

    class Config:
        from_attributes = True

class TaskCreate(BaseModel):
    project_id: str
    prompt: str

class TaskResponse(BaseModel):
    id: str
    project_id: str
    prompt: str
    status: str
    current_agent: str
    attempts: int
    plan_json: Optional[str] = None
    review_json: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class ExecutionRequest(BaseModel):
    task_id: Optional[str] = None
    project_id: str
    command: str
    timeout: int = 60

class ExecutionResponse(BaseModel):
    id: str
    command: str
    stdout: str
    stderr: str
    exit_code: int
    execution_time_ms: float
    created_at: datetime

    class Config:
        from_attributes = True

class AgentLogResponse(BaseModel):
    id: str
    task_id: str
    agent_name: str
    level: str
    message: str
    details_json: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class StepPlan(BaseModel):
    step_number: int
    agent: str
    action: str
    details: str
    file_target: Optional[str] = None
    command_target: Optional[str] = None

class PlanResponse(BaseModel):
    task_id: str
    summary: str
    steps: List[StepPlan]
