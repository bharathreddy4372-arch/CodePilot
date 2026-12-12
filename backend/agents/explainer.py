import logging
from typing import Dict, Any, List
from ..services.llm_service import llm_service, LLMUnavailableError

logger = logging.getLogger("CodePilot.Explainer")


class ExplainerAgent:
    """
    Explainer Agent: Visualizes architectural concepts, authentication flows, and explains
    codebase patterns. Uses the LLM (grounded in the actual files) when configured; falls
    back to framework-detection templates otherwise.
    """
    def explain_codebase(self, project_name: str, files: List[Dict[str, str]], language: str = "python") -> Dict[str, Any]:
        try:
            return self._llm_explain(project_name, files, language)
        except LLMUnavailableError:
            logger.info("Explainer: no LLM configured, using template fallback")
        except Exception as e:
            logger.warning(f"Explainer: LLM explanation failed ({e}), using template fallback")
        return self._heuristic_explain(project_name, files)

    def _llm_explain(self, project_name: str, files: List[Dict[str, str]], language: str) -> Dict[str, Any]:
        files_blob = "\n\n".join(f"--- {f['path']} ---\n{f['content'][:4000]}" for f in files)
        system_prompt = (
            "You are the Explainer agent in CodePilot AI. Explain this codebase's real architecture grounded in "
            "the actual files given — routes/endpoints, data flow, auth if present. Include a Mermaid flowchart "
            "(graph TD syntax). "
            'Respond with ONLY JSON: {"diagram_mermaid": "graph TD\\n    ...", "explanation_markdown": "...", "summary": "..."}.'
        )
        user_prompt = f"Project: {project_name}\nLanguage: {language}\nFiles:\n{files_blob}"
        result = llm_service.query_json(system_prompt, user_prompt)
        if "diagram_mermaid" not in result:
            raise LLMUnavailableError("Explainer LLM response missing 'diagram_mermaid'")
        result.setdefault("summary", f"Generated architectural flow breakdown for {len(files)} codebase files.")
        return result

    def _heuristic_explain(self, project_name: str, files: List[Dict[str, str]]) -> Dict[str, Any]:
        has_jwt = any("jwt" in f.get("content", "").lower() or "oauth2" in f.get("content", "").lower() for f in files)
        has_fastapi = any("fastapi" in f.get("content", "").lower() for f in files)
        has_express = any("express" in f.get("content", "").lower() for f in files)

        diagram = ""
        explanation_md = ""

        if has_jwt or has_fastapi:
            diagram = """graph TD
    A[Client User] -->|1. POST /token username password| B[FastAPI Endpoint]
    B -->|2. Verify Credentials| C{Database check}
    C -->|Success| D[Generate JWT Token HS256]
    D -->|3. Return access_token| A
    A -->|4. GET /protected with Bearer Token| E[OAuth2 Security Middleware]
    E -->|5. Decode and Verify JWT| F{Valid Signature?}
    F -->|Yes| G[Return Protected Resource]
    F -->|No| H[401 Unauthorized Response]
"""
            explanation_md = f"""# Code Architecture Explanation: {project_name}

## 1. Authentication & Security Flow
- **Token Issue**: User submits credentials to `/token`. The server verifies credentials against stored records and returns a signed **JWT Access Token** using `HS256`.
- **Middleware Validation**: Requests to protected routes must include `Authorization: Bearer <token>`. The FastAPI `OAuth2PasswordBearer` dependency decodes and verifies the signature before passing execution to route handlers.

## 2. API Endpoint Layout
- `GET /`: Healthcheck & system status endpoint.
- `POST /register`: Registers new user credentials.
- `POST /token`: Returns JWT bearer access token.
- `GET /protected`: Protected route accessible only with valid JWT.

## 3. Database & Data Models
- Pydantic models validate input schemas (`UserRegister`, `Token`).
- SQLAlchemy ORM maps relational entities to database tables.
"""
        elif has_express:
            diagram = """graph TD
    A[HTTP Client] -->|GET /api/todos| B[Express Router]
    B -->|Middleware JSON Body Parser| C[Route Handler]
    C -->|Query Items| D[Mock DB Array]
    D -->|JSON Array Response| A
"""
            explanation_md = f"""# Code Architecture Explanation: {project_name}

## 1. Express Router & Middleware
- Express JSON body parser middleware extracts payload data from incoming requests.
- Modular route handlers manage CRUD operations for resource endpoints.

## 2. Data Persistence
- Resources are persisted and manipulated in memory/SQL storage with strict validation.
"""
        else:
            diagram = """graph TD
    A[CLI Input] --> B[App Main Entry]
    B --> C[Process Core Business Logic]
    C --> D[Return Execution Result]
"""
            explanation_md = f"""# Code Architecture Explanation: {project_name}

## Overview
Executable script structure with modular function definitions and CLI entrypoint.
"""

        return {
            "diagram_mermaid": diagram,
            "explanation_markdown": explanation_md,
            "summary": f"Generated architectural flow breakdown for {len(files)} codebase files."
        }

explainer_agent = ExplainerAgent()
