from typing import Dict, Any
from ..sandbox.docker_runner import sandbox_runner
from ..sandbox.languages import DEFAULT_LANGUAGE

class ExecutionAgent:
    """
    Execution Agent: Interacts with the Docker / local sandbox runner to execute commands
    safely in isolation, selecting the correct per-language container image.
    """
    def run_command(self, project_id: str, command: str, timeout: int = 60,
                     language: str = DEFAULT_LANGUAGE, allow_network: bool = None) -> Dict[str, Any]:
        return sandbox_runner.execute_command(project_id, command, timeout, language=language, allow_network=allow_network)

execution_agent = ExecutionAgent()
