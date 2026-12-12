import logging
from typing import Dict, Any, List
from ..sandbox.docker_runner import sandbox_runner
from ..sandbox.languages import get_language_config
from ..services.llm_service import llm_service, LLMUnavailableError

logger = logging.getLogger("CodePilot.Tester")


class TestingAgent:
    """
    Testing Agent: Generates missing test files with the LLM (when configured) and executes
    the appropriate per-language test runner inside the sandbox.
    """
    def generate_missing_tests(self, existing_files: List[Dict[str, str]], language: str = "python") -> Dict[str, str]:
        if not existing_files or any(self._looks_like_test(f["path"]) for f in existing_files):
            return {}
        try:
            files_blob = "\n\n".join(
                f"--- {f['path']} ---\n{f['content'][:3000]}" for f in existing_files
            )
            system_prompt = (
                f"You are the Testing agent in CodePilot AI. This {language} project has no tests yet. Write "
                "test file(s) that exercise its actual public behavior. "
                'Respond with ONLY JSON: {"files": {"path/to/test_file": "full test file content"}}.'
            )
            result = llm_service.query_json(system_prompt, f"Project files:\n{files_blob}")
            files = result.get("files")
            if isinstance(files, dict) and files:
                return {path: content for path, content in files.items() if isinstance(content, str)}
        except LLMUnavailableError:
            logger.info("Tester: no LLM configured, skipping test generation for untested project")
        except Exception as e:
            logger.warning(f"Tester: LLM test generation failed ({e})")
        return {}

    def run_tests(self, project_id: str, existing_files: List[Dict[str, str]], language: str = "python") -> Dict[str, Any]:
        command = get_language_config(language)["test_cmd"]
        result = sandbox_runner.execute_command(project_id, command, language=language)

        passed = result["exit_code"] == 0
        return {
            "command": command,
            "passed": passed,
            "stdout": result["stdout"],
            "stderr": result["stderr"],
            "execution_time_ms": result["execution_time_ms"]
        }

    @staticmethod
    def _looks_like_test(path: str) -> bool:
        name = path.lower()
        return "test" in name or name.startswith("spec_") or "_spec." in name or ".spec." in name

testing_agent = TestingAgent()
