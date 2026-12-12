import os
import subprocess
from typing import Dict, Any, List
from ..config import settings

class GitAgent:
    """
    Git Agent: Handles git repository management, staging files, creating structured commits, diffing changes, and inspecting commit history.
    """
    def _run_git(self, project_id: str, args: List[str]) -> Dict[str, Any]:
        project_dir = os.path.join(settings.WORKSPACES_DIR, project_id)
        os.makedirs(project_dir, exist_ok=True)
        
        cmd = ["git"] + args
        try:
            res = subprocess.run(
                cmd,
                cwd=project_dir,
                capture_output=True,
                text=True,
                timeout=30
            )
            return {
                "command": " ".join(cmd),
                "stdout": res.stdout,
                "stderr": res.stderr,
                "exit_code": res.returncode
            }
        except Exception as e:
            return {
                "command": " ".join(cmd),
                "stdout": "",
                "stderr": f"Git execution error: {str(e)}",
                "exit_code": 1
            }

    def init_repo(self, project_id: str) -> Dict[str, Any]:
        return self._run_git(project_id, ["init"])

    def status(self, project_id: str) -> Dict[str, Any]:
        self.init_repo(project_id)
        return self._run_git(project_id, ["status", "--short"])

    def diff(self, project_id: str) -> Dict[str, Any]:
        return self._run_git(project_id, ["diff"])

    def commit(self, project_id: str, message: str) -> Dict[str, Any]:
        self.init_repo(project_id)
        # Configure user if needed
        self._run_git(project_id, ["config", "user.name", "CodePilot AI Agent"])
        self._run_git(project_id, ["config", "user.email", "agent@codepilot.ai"])
        
        # Stage all changes
        add_res = self._run_git(project_id, ["add", "."])
        if add_res["exit_code"] != 0:
            return add_res
            
        commit_res = self._run_git(project_id, ["commit", "-m", message])
        return commit_res

    def log(self, project_id: str, limit: int = 10) -> List[Dict[str, str]]:
        res = self._run_git(project_id, ["log", f"-n{limit}", "--pretty=format:%h|%an|%ar|%s"])
        if res["exit_code"] != 0 or not res["stdout"].strip():
            return []
            
        commits = []
        for line in res["stdout"].strip().split("\n"):
            parts = line.split("|")
            if len(parts) >= 4:
                commits.append({
                    "hash": parts[0],
                    "author": parts[1],
                    "date": parts[2],
                    "message": parts[3]
                })
        return commits

git_agent = GitAgent()
