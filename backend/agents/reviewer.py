import logging
from typing import Dict, Any, List
from ..services.llm_service import llm_service, LLMUnavailableError

logger = logging.getLogger("CodePilot.Reviewer")


class ReviewAgent:
    """
    Review Agent: Audits generated code for security vulnerabilities, quality, performance,
    and best practices. Uses the LLM when configured; falls back to a small set of substring
    checks otherwise (deliberately no artificial score floor — a genuinely bad review must be
    able to report a low score).
    """
    def review_codebase(self, files: List[Dict[str, str]], language: str = "python") -> Dict[str, Any]:
        try:
            return self._llm_review(files, language)
        except LLMUnavailableError:
            logger.info("Reviewer: no LLM configured, using heuristic checks")
        except Exception as e:
            logger.warning(f"Reviewer: LLM review failed ({e}), using heuristic checks")
        return self._heuristic_review(files)

    def _llm_review(self, files: List[Dict[str, str]], language: str) -> Dict[str, Any]:
        files_blob = "\n\n".join(f"--- {f['path']} ---\n{f['content'][:4000]}" for f in files)
        system_prompt = (
            "You are the Review agent in CodePilot AI, auditing generated code for security, quality, "
            "performance, and readability issues. Be honest — a genuinely clean small project can score high, "
            "but real problems (hardcoded secrets, injection risks, missing error handling) must lower the score. "
            'Respond with ONLY JSON: {"score": int (0-100), "status": "APPROVED"|"NEEDS_REVISION", '
            '"security_issues": [str], "recommendations": [str], "audit_summary": str}.'
        )
        user_prompt = f"Language: {language}\nFiles:\n{files_blob}"
        result = llm_service.query_json(system_prompt, user_prompt)
        if "score" not in result:
            raise LLMUnavailableError("Reviewer LLM response missing 'score'")
        result.setdefault("security_issues", [])
        result.setdefault("recommendations", [])
        result.setdefault("status", "APPROVED" if result["score"] >= 80 else "NEEDS_REVISION")
        result.setdefault("audit_summary", f"LLM audit completed for {len(files)} files.")
        return result

    def _heuristic_review(self, files: List[Dict[str, str]]) -> Dict[str, Any]:
        security_issues = []
        quality_score = 95
        recommendations = []

        for file_obj in files:
            path = file_obj["path"]
            content = file_obj.get("content", "")

            if "password = \"123456\"" in content or "api_key = \"sk-" in content:
                security_issues.append(f"Hardcoded sensitive secret found in `{path}`. Recommend using environment variables.")
                quality_score -= 10

            if "SELECT * FROM" in content and "%s" in content:
                security_issues.append(f"Potential SQL injection pattern in `{path}`. Recommend parametrized ORM queries.")
                quality_score -= 15

            if "time.sleep(" in content and "fastapi" in content:
                recommendations.append(f"Found synchronous `time.sleep` in async context inside `{path}`. Use `asyncio.sleep` instead.")
                quality_score -= 5

        quality_score = max(quality_score, 0)
        return {
            "score": quality_score,
            "status": "APPROVED" if quality_score >= 80 else "NEEDS_REVISION",
            "security_issues": security_issues,
            "recommendations": recommendations,
            "audit_summary": f"Heuristic audit completed for {len(files)} codebase files. Overall quality score: {quality_score}/100."
        }

review_agent = ReviewAgent()
