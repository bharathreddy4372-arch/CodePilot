import os
import json
import datetime
import logging
from typing import Dict, Any, List, Callable

from sqlalchemy.orm import Session

from ..models import Task, Project, TaskExecution, AgentLog, ProjectFile
from ..services.file_manager import file_manager
from ..sandbox.languages import get_language_config
from .planner import planner_agent
from .coder import coding_agent
from .executor import execution_agent
from .debugger import debug_agent
from .dependency import dependency_agent
from .tester import testing_agent
from .documentation import documentation_agent
from .reviewer import review_agent

logger = logging.getLogger("CodePilot.Orchestrator")

class AgentOrchestrator:
    def __init__(self):
        self.listeners: List[Callable[[Dict[str, Any]], None]] = []

    def register_listener(self, listener: Callable[[Dict[str, Any]], None]):
        self.listeners.append(listener)

    def _emit_event(self, event_type: str, data: Dict[str, Any]):
        payload = {"event": event_type, "timestamp": datetime.datetime.utcnow().isoformat(), "data": data}
        for listener in self.listeners:
            try:
                listener(payload)
            except Exception as e:
                logger.error(f"Listener notification error: {e}")

    def _log_agent(self, db: Session, task_id: str, agent_name: str, level: str, message: str, details: Any = None):
        log_entry = AgentLog(
            id=f"log_{int(datetime.datetime.utcnow().timestamp()*1000)}_{os.urandom(3).hex()}",
            task_id=task_id,
            agent_name=agent_name,
            level=level,
            message=message,
            details_json=json.dumps(details) if details else None
        )
        db.add(log_entry)
        db.commit()

        self._emit_event("agent_log", {
            "task_id": task_id,
            "agent": agent_name,
            "level": level,
            "message": message,
            "details": details
        })

    def run_task(self, db: Session, task_id: str, max_attempts: int = 5) -> Task:
        """Runs the full pipeline for a task. Any unhandled failure is caught here, persisted
        onto the Task row (status="failed" + error_message), and re-raised so a Celery-based
        caller can retry — previously a failure just left the task stuck in "in_progress"."""
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            raise ValueError(f"Task {task_id} not found")

        project = db.query(Project).filter(Project.id == task.project_id).first()
        if not project:
            raise ValueError(f"Project {task.project_id} not found")

        try:
            return self._run_pipeline(db, task, project, max_attempts)
        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            try:
                task.status = "failed"
                task.error_message = str(e)[:2000]
                task.current_agent = "Failed"
                db.commit()
                self._emit_event("task_status", {"task_id": task_id, "status": "failed"})
                self._log_agent(db, task_id, "Orchestrator", "error", f"Task failed: {e}")
            except Exception as log_err:
                logger.error(f"Failed to persist failure state for task {task_id}: {log_err}")
            raise

    def _run_pipeline(self, db: Session, task: Task, project: Project, max_attempts: int) -> Task:
        task_id = task.id
        language = project.language or "python"

        task.status = "in_progress"
        db.commit()
        self._emit_event("task_status", {"task_id": task_id, "status": "in_progress"})

        # Step 1: PLANNER AGENT
        task.current_agent = "Planner"
        db.commit()
        self._log_agent(db, task_id, "Planner", "info", f"Decomposing task requirements: '{task.prompt}'")

        existing_files_db = db.query(ProjectFile).filter(ProjectFile.project_id == project.id).all()
        existing_files_list = [{"path": f.path, "content": f.content, "language": f.language} for f in existing_files_db]

        plan = planner_agent.plan_task(task.prompt, existing_files_list, language)
        task.plan_json = json.dumps(plan)
        db.commit()
        self._log_agent(db, task_id, "Planner", "success", "Execution roadmap generated successfully.", details=plan)

        # Step 2: CODING AGENT
        task.current_agent = "Coder"
        db.commit()
        self._log_agent(db, task_id, "Coder", "info", "Generating and writing project files...")

        generated_files = coding_agent.generate_files(task.prompt, existing_files_list, language, project.framework)
        for path, content in generated_files.items():
            file_manager.update_project_file(db, project.id, path, content)
            self._log_agent(db, task_id, "Coder", "info", f"Created/Updated file: `{path}`")

        self._log_agent(db, task_id, "Coder", "success", f"Generated {len(generated_files)} files across project repository.")

        # Step 3: EXECUTION & SELF-CORRECTION LOOP
        task.current_agent = "Execution"
        db.commit()

        cmd = get_language_config(language)["test_cmd"]

        attempts = 0
        success = False

        while attempts < max_attempts and not success:
            attempts += 1
            task.attempts = attempts
            db.commit()

            self._log_agent(db, task_id, "Execution", "info", f"Sandbox Execution Attempt {attempts}/{max_attempts}: Running `{cmd}`")

            exec_res = execution_agent.run_command(project.id, cmd, language=language)

            task_exec = TaskExecution(
                id=f"exec_{int(datetime.datetime.utcnow().timestamp()*1000)}_{os.urandom(3).hex()}",
                task_id=task_id,
                command=cmd,
                stdout=exec_res["stdout"],
                stderr=exec_res["stderr"],
                exit_code=exec_res["exit_code"],
                execution_time_ms=exec_res["execution_time_ms"]
            )
            db.add(task_exec)
            db.commit()

            self._emit_event("terminal_output", {
                "task_id": task_id,
                "command": cmd,
                "stdout": exec_res["stdout"],
                "stderr": exec_res["stderr"],
                "exit_code": exec_res["exit_code"]
            })

            if exec_res["exit_code"] == 0:
                success = True
                self._log_agent(db, task_id, "Execution", "success", f"Command `{cmd}` executed cleanly with exit code 0.")
                break

            # If failed: DEBUGGER AGENT
            task.current_agent = "Debugger"
            db.commit()
            self._log_agent(db, task_id, "Debugger", "warning", f"Sandbox command `{cmd}` returned non-zero exit code ({exec_res['exit_code']}). Parsing logs...")

            curr_files = db.query(ProjectFile).filter(ProjectFile.project_id == project.id).all()
            curr_files_list = [{"path": f.path, "content": f.content} for f in curr_files]

            diagnosis = debug_agent.diagnose_error(cmd, exec_res["stdout"], exec_res["stderr"], curr_files_list, language)
            self._log_agent(db, task_id, "Debugger", "info", f"Error Diagnosis: [{diagnosis['error_type']}] {diagnosis['root_cause']}", details=diagnosis)

            # Action based on diagnosis
            if diagnosis["error_type"] == "CommandNotFound":
                cmd = get_language_config(language)["test_cmd"]
                self._log_agent(db, task_id, "Debugger", "info", f"Switched test execution command to `{cmd}` for reliable execution.")
                if diagnosis.get("missing_package"):
                    files_dict = {f.path: f.content for f in curr_files}
                    dep_res = dependency_agent.resolve_dependency(project.id, diagnosis["missing_package"], files_dict, language)
                    if dep_res.get("updated_file") and dep_res.get("updated_content") is not None:
                        file_manager.update_project_file(db, project.id, dep_res["updated_file"], dep_res["updated_content"])
                        self._log_agent(db, task_id, "Dependency", "success", f"Installed `{diagnosis['missing_package']}` and updated `{dep_res['updated_file']}`.")

            elif diagnosis["recommended_agent"] == "Dependency" and diagnosis["missing_package"]:
                task.current_agent = "Dependency"
                db.commit()
                self._log_agent(db, task_id, "Dependency", "info", f"Auto-installing missing dependency: `{diagnosis['missing_package']}`")

                files_dict = {f.path: f.content for f in curr_files}
                dep_res = dependency_agent.resolve_dependency(project.id, diagnosis["missing_package"], files_dict, language)

                if dep_res.get("updated_file") and dep_res.get("updated_content") is not None:
                    file_manager.update_project_file(db, project.id, dep_res["updated_file"], dep_res["updated_content"])

                self._log_agent(db, task_id, "Dependency", "success", f"Installed `{diagnosis['missing_package']}` and updated dependencies.")

            else:
                # Patch code using the Debugger's LLM-generated fix (when available)
                task.current_agent = "Coder"
                db.commit()
                self._log_agent(db, task_id, "Coder", "info", f"Applying automated bug fix patch to resolve {diagnosis['error_type']}...")

                patched_files = diagnosis.get("patched_files") or {}
                if patched_files:
                    for path, content in patched_files.items():
                        if isinstance(content, str):
                            file_manager.update_project_file(db, project.id, path, content)
                            self._log_agent(db, task_id, "Coder", "success", f"Patched `{path}` per debugger diagnosis.")
                else:
                    self._log_agent(db, task_id, "Coder", "warning", "No automated patch available for this error (no LLM configured); manual review needed.")

        # Step 4: TESTING AGENT — generate any missing tests, then run the suite
        task.current_agent = "Tester"
        db.commit()
        self._log_agent(db, task_id, "Tester", "info", "Checking test coverage and executing automated test suite...")

        all_project_files = db.query(ProjectFile).filter(ProjectFile.project_id == project.id).all()
        files_data = [{"path": f.path, "content": f.content} for f in all_project_files]

        generated_tests = testing_agent.generate_missing_tests(files_data, language)
        for path, content in generated_tests.items():
            file_manager.update_project_file(db, project.id, path, content)
            self._log_agent(db, task_id, "Tester", "info", f"Generated missing test file: `{path}`")
        if generated_tests:
            all_project_files = db.query(ProjectFile).filter(ProjectFile.project_id == project.id).all()
            files_data = [{"path": f.path, "content": f.content} for f in all_project_files]

        test_res = testing_agent.run_tests(project.id, files_data, language)
        self._log_agent(db, task_id, "Tester", "success" if test_res["passed"] else "warning",
                        f"Test Suite Status: {'PASSED' if test_res['passed'] else 'FAILED'}", details=test_res)

        # Step 5: REVIEW AGENT (runs before Documentation so the README can cite the audit)
        task.current_agent = "Reviewer"
        db.commit()
        self._log_agent(db, task_id, "Reviewer", "info", "Conducting code quality, security, and performance audit...")

        rev_res = review_agent.review_codebase(files_data, language)
        task.review_json = json.dumps(rev_res)
        db.commit()
        self._log_agent(db, task_id, "Reviewer", "success", f"Audit Completed. Quality Score: {rev_res['score']}/100.", details=rev_res)

        # Step 6: DOCUMENTATION AGENT
        task.current_agent = "Documentation"
        db.commit()
        self._log_agent(db, task_id, "Documentation", "info", "Generating README.md grounded in test & review results...")

        readme_content = documentation_agent.generate_documentation(task.prompt, project.name, files_data, test_res, rev_res, language)
        file_manager.update_project_file(db, project.id, "README.md", readme_content, language="markdown")
        self._log_agent(db, task_id, "Documentation", "success", "Created `README.md` documentation artifact.")

        # Final Status Update
        task.status = "completed" if success or test_res["passed"] else "completed_with_warnings"
        task.current_agent = "Done"
        db.commit()

        self._emit_event("task_status", {"task_id": task_id, "status": task.status})
        self._log_agent(db, task_id, "Orchestrator", "success", f"Task workflow finished with status: {task.status.upper()}")

        return task

orchestrator = AgentOrchestrator()
