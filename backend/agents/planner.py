import logging
from typing import Dict, Any, List
from ..services.llm_service import llm_service, LLMUnavailableError

logger = logging.getLogger("CodePilot.Planner")

PIPELINE_AGENTS = ["Planner", "Coder", "Execution", "Debugger", "Dependency", "Tester", "Reviewer", "Documentation"]


class PlannerAgent:
    """
    Planner Agent: Decomposes natural language user requests into a structured multi-step
    execution plan. Uses the configured LLM when available; falls back to a deterministic
    template plan when no provider is configured, so the app stays usable without a key.
    """
    def plan_task(self, prompt: str, existing_files: List[Dict[str, str]], language: str = "python") -> Dict[str, Any]:
        try:
            return self._llm_plan(prompt, existing_files, language)
        except LLMUnavailableError:
            logger.info("Planner: no LLM configured, using template fallback")
        except Exception as e:
            logger.warning(f"Planner: LLM planning failed ({e}), using template fallback")
        return self._heuristic_plan(prompt, existing_files)

    def _llm_plan(self, prompt: str, existing_files: List[Dict[str, str]], language: str) -> Dict[str, Any]:
        file_tree = "\n".join(f"- {f['path']}" for f in existing_files) or "(empty project)"
        system_prompt = (
            "You are the Planner agent in CodePilot AI, an autonomous multi-agent software engineering system. "
            f"The pipeline stages run in this order: {', '.join(PIPELINE_AGENTS)}. "
            "Given a user's task prompt and the current project file tree, produce a concise execution plan. "
            'Respond with ONLY JSON: {"summary": str, "steps": [{"step_number": int, "agent": str, '
            '"action": str, "details": str, "file_target": str|null, "command_target": str|null}]}. '
            "Cover requirements analysis, code generation, sandbox execution/testing, and documentation/review. "
            "Keep it to 5-8 steps."
        )
        user_prompt = f"Task: {prompt}\nProject language: {language}\nExisting files:\n{file_tree}"
        plan = llm_service.query_json(system_prompt, user_prompt)
        if not isinstance(plan.get("steps"), list) or not plan["steps"]:
            raise LLMUnavailableError("Planner LLM response missing 'steps'")
        plan.setdefault("summary", f"Execution roadmap for: '{prompt}'")
        return plan

    def _heuristic_plan(self, prompt: str, existing_files: List[Dict[str, str]]) -> Dict[str, Any]:
        prompt_lower = prompt.lower()
        steps = []

        steps.append({
            "step_number": 1,
            "agent": "Planner",
            "action": "Analyze Requirements",
            "details": f"Deconstructed user prompt: '{prompt}'. Inspected {len(existing_files)} existing project files."
        })

        target_file = "main.py"
        if "node" in prompt_lower or "express" in prompt_lower or "react" in prompt_lower:
            target_file = "server.js" if "express" in prompt_lower else "index.js"

        steps.append({
            "step_number": 2,
            "agent": "Coder",
            "action": "Generate / Patch Code",
            "details": "Create or update application logic files and dependencies according to prompt specifications.",
            "file_target": target_file
        })

        cmd = "pytest" if "python" in prompt_lower or "fastapi" in prompt_lower or target_file.endswith(".py") else "npm test"
        steps.append({
            "step_number": 3,
            "agent": "Executor",
            "action": "Sandbox Execution",
            "details": f"Run command '{cmd}' inside isolated Docker sandbox environment.",
            "command_target": cmd
        })

        steps.append({
            "step_number": 4,
            "agent": "Debugger",
            "action": "Traceback & Error Fixing Loop",
            "details": "Monitor sandbox stdout/stderr logs. If errors or missing packages occur, trigger Debugger & Dependency agents iteratively."
        })

        steps.append({
            "step_number": 5,
            "agent": "Tester",
            "action": "Automated Testing Verification",
            "details": "Execute verification test suite to ensure zero failing assertions."
        })

        steps.append({
            "step_number": 6,
            "agent": "Documentation",
            "action": "Generate Documentation & Code Audit",
            "details": "Generate updated README.md, API specs, and perform security/performance code audit."
        })

        return {
            "summary": f"Execution roadmap created for: '{prompt}'",
            "steps": steps
        }

planner_agent = PlannerAgent()
