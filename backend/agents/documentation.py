import datetime
import logging
from typing import Dict, Any, List, Optional
from ..services.llm_service import llm_service, LLMUnavailableError
from ..sandbox.languages import get_language_config

logger = logging.getLogger("CodePilot.Documentation")


class DocumentationAgent:
    """
    Documentation Agent: Autonomously generates README.md grounded in the actual project
    files and the real test/review results — never claims tests passed or a security audit
    passed unless the results actually say so (the old template always claimed success).
    """
    def generate_documentation(self, prompt: str, project_name: str, files: List[Dict[str, str]],
                                test_result: Optional[Dict[str, Any]] = None,
                                review_result: Optional[Dict[str, Any]] = None,
                                language: str = "python") -> str:
        try:
            return self._llm_generate(prompt, project_name, files, test_result, review_result, language)
        except LLMUnavailableError:
            logger.info("Documentation: no LLM configured, using template fallback")
        except Exception as e:
            logger.warning(f"Documentation: LLM generation failed ({e}), using template fallback")
        return self._heuristic_generate(prompt, project_name, files, test_result, review_result, language)

    def _llm_generate(self, prompt, project_name, files, test_result, review_result, language) -> str:
        file_list = "\n".join(f"- {f['path']}" for f in files)
        test_summary = self._test_summary(test_result)
        review_summary = self._review_summary(review_result)
        system_prompt = (
            "You are the Documentation agent in CodePilot AI. Write a clear, accurate README.md in Markdown for "
            "the generated project. Ground every claim in the actual test/review results given — never claim "
            "tests passed or a security audit passed unless the results say so. "
            'Respond with ONLY JSON: {"readme": "full markdown content"}.'
        )
        user_prompt = (
            f"Project: {project_name}\nLanguage: {language}\nOriginal task: {prompt}\n"
            f"Files:\n{file_list}\nTest result: {test_summary}\nReview result: {review_summary}"
        )
        result = llm_service.query_json(system_prompt, user_prompt)
        readme = result.get("readme")
        if not readme or not isinstance(readme, str):
            raise LLMUnavailableError("Documentation LLM response missing 'readme'")
        return readme

    def _heuristic_generate(self, prompt, project_name, files, test_result, review_result, language) -> str:
        file_list_str = "\n".join([f"- `{f['path']}` ({f.get('language', 'text')})" for f in files])
        lang_cfg = get_language_config(language)

        test_line = "Not yet run." if not test_result else ("PASSED" if test_result.get("passed") else "FAILED — see sandbox logs.")
        review_line = "Not yet reviewed." if not review_result else f"{review_result.get('score')}/100 ({review_result.get('status')})"

        return f"""# {project_name}

> **Generated autonomously by CodePilot AI** on {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}

## Overview
This repository was developed autonomously to fulfill the task prompt:
**"{prompt}"**

## Project Architecture & Files
{file_list_str}

## Quick Start & Execution

### Running Locally
```bash
{lang_cfg['run_cmd']}
```

### Running Tests
```bash
{lang_cfg['test_cmd']}
```

### Sandbox & Docker Deployment
```bash
docker build -t {project_name.lower().replace(' ', '-')}:latest .
docker run -p 8000:8000 {project_name.lower().replace(' ', '-')}:latest
```

## Verification Status
- Automated Test Suite: {test_line}
- Code Review Score: {review_line}
"""

    @staticmethod
    def _test_summary(test_result: Optional[Dict[str, Any]]) -> str:
        if not test_result:
            return "not run"
        if test_result.get("passed"):
            return "PASSED"
        return f"FAILED: {str(test_result.get('stderr', ''))[:500]}"

    @staticmethod
    def _review_summary(review_result: Optional[Dict[str, Any]]) -> str:
        if not review_result:
            return "not reviewed"
        issues = len(review_result.get("security_issues", []))
        return f"score {review_result.get('score')}/100, {issues} security issue(s)"

documentation_agent = DocumentationAgent()
