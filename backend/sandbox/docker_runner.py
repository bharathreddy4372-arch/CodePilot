import os
import time
import subprocess
import shlex
import logging
from typing import Dict, Any, Optional
from ..config import settings
from .languages import get_language_config, DEFAULT_LANGUAGE, LANGUAGES

logger = logging.getLogger("CodePilot.Sandbox")

# Commands that legitimately need registry/network access even though test/run commands don't —
# used to keep containers network-isolated by default and only open network access for installs.
_INSTALL_COMMAND_PREFIXES = (
    "pip install", "pip3 install", "npm install", "npm i ", "yarn add", "pnpm add",
    "go get", "go mod", "cargo add", "dotnet add", "composer require", "composer install",
    "gem install", "bundle install", "apt-get", "apk add",
)


class SandboxError(Exception):
    """A Docker container was available but a specific run failed unexpectedly (bad image,
    daemon hiccup mid-call, etc). Callers surface this as a real failure instead of silently
    re-running the command unsandboxed on the host, which used to mask real sandbox errors."""


class SandboxRunner:
    def __init__(self):
        self.docker_client = None
        if settings.DOCKER_ENABLED:
            try:
                import docker
                self.docker_client = docker.from_env()
                self.docker_client.ping()
                logger.info("Docker daemon connected successfully.")
            except Exception as e:
                logger.warning(
                    f"DOCKER_ENABLED=true but the Docker daemon isn't reachable ({e}). "
                    "Falling back to an UNSANDBOXED local subprocess runner until Docker Desktop is started."
                )
                self.docker_client = None

    def get_status(self) -> Dict[str, Any]:
        is_docker = False
        active_containers = 0
        docker_version = "N/A"

        if self.docker_client:
            try:
                self.docker_client.ping()
                is_docker = True
                active_containers = len(self.docker_client.containers.list())
                docker_version = self.docker_client.version().get("Version", "Connected")
            except Exception:
                is_docker = False

        if is_docker:
            mode = "Docker Container Sandbox"
        elif settings.DOCKER_ENABLED:
            mode = "Isolated Local Subprocess Sandbox (UNSANDBOXED — Docker daemon unreachable)"
        else:
            mode = "Isolated Local Subprocess Sandbox (Docker explicitly disabled)"

        return {
            "docker_available": is_docker,
            "mode": mode,
            "docker_version": docker_version,
            "active_containers": active_containers,
            "cpu_limit": settings.SANDBOX_CPU_LIMIT,
            "memory_limit": settings.SANDBOX_MEMORY_LIMIT,
            "timeout_seconds": settings.SANDBOX_TIMEOUT,
            "workspaces_dir": os.path.abspath(settings.WORKSPACES_DIR),
            "allowed_commands": settings.ALLOWED_COMMANDS,
            "supported_languages": sorted(LANGUAGES.keys()),
        }

    def execute_command(self, project_id: str, command: str, timeout: int = None,
                         language: str = DEFAULT_LANGUAGE, allow_network: Optional[bool] = None) -> Dict[str, Any]:
        timeout = timeout or settings.SANDBOX_TIMEOUT
        start_time = time.time()
        project_dir = os.path.join(settings.WORKSPACES_DIR, project_id)
        os.makedirs(project_dir, exist_ok=True)

        cmd_tokens = shlex.split(command)
        if not cmd_tokens:
            return {"stdout": "", "stderr": "Empty command provided.", "exit_code": 1, "execution_time_ms": 0.0}

        cmd_base = cmd_tokens[0]
        if cmd_base not in settings.ALLOWED_COMMANDS and not any(cmd_base.endswith(ext) for ext in [".exe", ".bat", ".cmd", ".sh"]):
            return {
                "stdout": "",
                "stderr": f"Command '{cmd_base}' is restricted by sandbox security policy.",
                "exit_code": 126,
                "execution_time_ms": round((time.time() - start_time) * 1000, 2),
            }

        if allow_network is None:
            allow_network = any(command.startswith(p) or f" {p}" in command for p in _INSTALL_COMMAND_PREFIXES)

        if self.docker_client:
            try:
                return self._execute_docker(project_dir, command, timeout, start_time, language, allow_network)
            except SandboxError as e:
                # A container was expected to run but the call itself failed — surface the real
                # error instead of quietly re-running the command unsandboxed on the host.
                logger.error(str(e))
                exec_time = round((time.time() - start_time) * 1000, 2)
                return {"stdout": "", "stderr": str(e), "exit_code": 1, "execution_time_ms": exec_time}

        # Docker was never connected at all (unavailable at startup, or DOCKER_ENABLED=false) —
        # degrade to an unsandboxed host subprocess, logged loudly every time (not silently).
        logger.warning(f"Sandbox running UNSANDBOXED on host (Docker unavailable): {command}")
        return self._execute_local_sandbox(project_dir, command, timeout, start_time)

    def _execute_docker(self, project_dir: str, command: str, timeout: int, start_time: float,
                         language: str, allow_network: bool) -> Dict[str, Any]:
        lang_cfg = get_language_config(language)
        image = lang_cfg["docker_image"]
        container = None
        try:
            container = self.docker_client.containers.run(
                image=image,
                command=f"sh -c {shlex.quote(command)}",
                volumes={os.path.abspath(project_dir): {"bind": "/app", "mode": "rw"}},
                working_dir="/app",
                detach=True,
                mem_limit=settings.SANDBOX_MEMORY_LIMIT,
                nano_cpus=int(settings.SANDBOX_CPU_LIMIT * 1e9),
                network_disabled=not allow_network,
                cap_drop=["ALL"],
                security_opt=["no-new-privileges"],
                pids_limit=256,
            )

            try:
                result = container.wait(timeout=timeout)
                exit_code = result.get("StatusCode", 0)
                stdout = container.logs(stdout=True, stderr=False).decode("utf-8", errors="replace")
                stderr = container.logs(stdout=False, stderr=True).decode("utf-8", errors="replace")
            except Exception:
                try:
                    container.kill()
                except Exception:
                    pass
                exit_code = 124
                stdout = ""
                stderr = f"Execution timed out after {timeout} seconds."

            exec_time = round((time.time() - start_time) * 1000, 2)
            return {"stdout": stdout, "stderr": stderr, "exit_code": exit_code, "execution_time_ms": exec_time}

        except Exception as e:
            raise SandboxError(f"Docker execution error ({image}): {e}") from e
        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except Exception:
                    pass

    def _execute_local_sandbox(self, project_dir: str, command: str, timeout: int, start_time: float) -> Dict[str, Any]:
        try:
            process = subprocess.Popen(
                command,
                shell=True,
                cwd=project_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            try:
                stdout, stderr = process.communicate(timeout=timeout)
                exit_code = process.returncode
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                exit_code = 124
                stderr += f"\n[Sandbox Warning] Command timed out after {timeout} seconds."

            exec_time = round((time.time() - start_time) * 1000, 2)
            return {
                "stdout": stdout or "",
                "stderr": stderr or "",
                "exit_code": exit_code,
                "execution_time_ms": exec_time
            }
        except Exception as e:
            exec_time = round((time.time() - start_time) * 1000, 2)
            return {
                "stdout": "",
                "stderr": f"Local sandbox process execution failed: {str(e)}",
                "exit_code": 1,
                "execution_time_ms": exec_time
            }

sandbox_runner = SandboxRunner()
