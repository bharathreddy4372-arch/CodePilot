import re
import logging
from typing import Dict, Any, List
from ..services.llm_service import llm_service, LLMUnavailableError

logger = logging.getLogger("CodePilot.Debugger")


class DebugAgent:
    """
    Debug Agent: Parses tracebacks and failed test/build output to diagnose root causes.
    Cheap regex checks catch common, unambiguous failures instantly (missing module, command
    not found); anything else is handed to the LLM (when configured) along with the current
    file contents so it can return an actual patch, not just a category label.
    """
    def diagnose_error(self, command: str, stdout: str, stderr: str, files: List[Dict[str, str]],
                        language: str = "python") -> Dict[str, Any]:
        combined_logs = (stdout + "\n" + stderr).strip()
        diagnosis = self._regex_diagnose(command, combined_logs)

        if diagnosis["recommended_agent"] == "Coder":
            try:
                diagnosis = self._llm_diagnose_and_patch(command, combined_logs, files, diagnosis, language)
            except LLMUnavailableError:
                logger.info("Debugger: no LLM configured, using regex-only diagnosis (no auto-patch)")
            except Exception as e:
                logger.warning(f"Debugger: LLM patch generation failed ({e}), using regex-only diagnosis")

        return diagnosis

    def _regex_diagnose(self, command: str, combined_logs: str) -> Dict[str, Any]:
        diagnosis = {
            "error_type": "Unknown",
            "root_cause": "Unspecified execution failure.",
            "recommended_agent": "Coder",
            "missing_package": None,
            "target_file": None,
            "patch_instructions": None,
            "patched_files": None,
        }

        logs_lower = combined_logs.lower()
        if ("not recognized" in logs_lower or "command not found" in logs_lower or ": not found" in logs_lower) and "pytest" in command:
            diagnosis["error_type"] = "CommandNotFound"
            diagnosis["root_cause"] = "Pytest binary CLI wrapper not found on system PATH. Switching execution runner to 'python -m pytest'."
            diagnosis["recommended_agent"] = "Execution"
            diagnosis["missing_package"] = "pytest"
            return diagnosis

        mod_match = re.search(r"ModuleNotFoundError: No module named ['\"]([^'\"]+)['\"]", combined_logs)
        if not mod_match:
            mod_match = re.search(r"ImportError: cannot import name ['\"]([^'\"]+)['\"]", combined_logs)
        if not mod_match:
            mod_match = re.search(r"Cannot find module ['\"]([^'\"]+)['\"]", combined_logs)
        if mod_match:
            pkg_name = mod_match.group(1).split(".")[0]
            diagnosis["error_type"] = "ModuleNotFoundError"
            diagnosis["root_cause"] = f"Missing package or module: '{pkg_name}'"
            diagnosis["recommended_agent"] = "Dependency"
            diagnosis["missing_package"] = pkg_name
            return diagnosis

        syn_match = re.search(r"SyntaxError: (.+)", combined_logs)
        if syn_match:
            diagnosis["error_type"] = "SyntaxError"
            diagnosis["root_cause"] = f"Syntax Error detected: {syn_match.group(1)}"
            diagnosis["patch_instructions"] = "Fix syntax error, check indentation, closing brackets, or quotes."
            return diagnosis

        if "AssertionError" in combined_logs or "FAILED" in combined_logs:
            diagnosis["error_type"] = "AssertionError"
            diagnosis["root_cause"] = "Test assertion failure detected in verification test suite."
            diagnosis["patch_instructions"] = "Align implementation behavior with test expectations."
            return diagnosis

        name_match = re.search(r"(NameError|AttributeError): (.+)", combined_logs)
        if name_match:
            diagnosis["error_type"] = name_match.group(1)
            diagnosis["root_cause"] = name_match.group(2)
            diagnosis["patch_instructions"] = f"Fix variable name or property reference: {name_match.group(2)}"
            return diagnosis

        return diagnosis

    def _llm_diagnose_and_patch(self, command: str, combined_logs: str, files: List[Dict[str, str]],
                                 prior_diagnosis: Dict[str, Any], language: str) -> Dict[str, Any]:
        files_blob = "\n\n".join(f"--- {f['path']} ---\n{f['content'][:4000]}" for f in files)
        system_prompt = (
            "You are the Debug agent in CodePilot AI. A sandbox command failed. Diagnose the root cause and "
            "provide an exact fix as full corrected file contents (not a diff). "
            'Respond with ONLY JSON: {"error_type": str, "root_cause": str, '
            '"recommended_agent": "Coder"|"Dependency"|"Execution", "missing_package": str|null, '
            '"target_file": str|null, "patch_instructions": str, '
            '"patched_files": {"path": "full corrected file content"}}'
        )
        user_prompt = f"Command: {command}\nLanguage: {language}\nLogs:\n{combined_logs[:2000]}\n\nProject files:\n{files_blob}"
        result = llm_service.query_json(system_prompt, user_prompt)
        if "error_type" not in result:
            raise LLMUnavailableError("Debugger LLM response missing 'error_type'")
        merged = dict(prior_diagnosis)
        merged.update(result)
        return merged

debug_agent = DebugAgent()
