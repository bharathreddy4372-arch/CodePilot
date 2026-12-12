# CodePilot AI - Autonomous AI Software Engineer Platform

CodePilot AI is an autonomous, end-to-end AI software engineering system capable of understanding complex user requirements, planning multi-step roadmaps, generating and modifying multi-file projects, executing code safely inside Docker/local sandboxes, parsing runtime tracebacks, automatically installing missing dependencies, fixing bugs in an iterative self-correction loop, and producing complete test suites and documentation.

---

## 🌟 Key Architecture & Multi-Agent Design

```
                       ┌─────────────────────────┐
                       │   Next.js 15 Frontend   │
                       │  (Workbench Workspace)  │
                       └────────────┬────────────┘
                                    │ HTTP / WebSockets
                                    ▼
                       ┌─────────────────────────┐
                       │     FastAPI Backend     │
                       └────────────┬────────────┘
                                    │
           ┌────────────────────────┼────────────────────────┐
           ▼                        ▼                        ▼
┌──────────────────┐     ┌─────────────────────┐    ┌─────────────────┐
│ Multi-Agent Loop │     │    File Manager     │    │ Database & State│
│ Orchestration    │     │ Workspace Sync      │    │ (SQLAlchemy DB) │
└──────────┬───────┘     └──────────┬──────────┘    └─────────────────┘
           │                        │
           ▼                        ▼
┌─────────────────────────────────────────────────────────────────────┐
│                 Docker / Isolated Sandbox Runner                   │
│   (Run Pytest, npm, python, go, cargo, Docker Compose in sandbox)   │
└─────────────────────────────────────────────────────────────────────┘
```

### Agents & Responsibilities
1. **Planner Agent (`backend/agents/planner.py`)**: Decomposes natural language prompts into a structured execution roadmap.
2. **Coding Agent (`backend/agents/coder.py`)**: Generates multi-file code structures (e.g. `main.py`, `models.py`, `test_main.py`, `requirements.txt`, `Dockerfile`, `README.md`).
3. **Execution Agent (`backend/agents/executor.py`)**: Interacts with the Docker container runner to execute commands and capture `stdout`/`stderr` logs.
4. **Debug Agent (`backend/agents/debugger.py`)**: Parses tracebacks (`ModuleNotFoundError`, `SyntaxError`, `AssertionError`) and formulates repair instructions.
5. **Dependency Agent (`backend/agents/dependency.py`)**: Auto-installs missing packages (`pip install`, `npm install`) and updates `requirements.txt`/`package.json`.
6. **Testing Agent (`backend/agents/tester.py`)**: Runs automated verification test harnesses (`pytest`, `jest`).
7. **Documentation Agent (`backend/agents/documentation.py`)**: Autonomously creates `README.md` documentation and API specs.
8. **Review Agent (`backend/agents/reviewer.py`)**: Performs code quality, security vulnerability, and performance audits.

---

## 🚀 Quick Start Guide

Run all commands from the project root directory (`d:\genai_projects\CodePilot`):

### 1. Run FastAPI Backend
```bash
# Install backend dependencies
pip install -r backend/requirements.txt

# Start FastAPI server via launcher script (handles reload subprocesses seamlessly)
python run_backend.py
```

### 2. Run Next.js Frontend
```bash
# Navigate to frontend directory
cd frontend
npm install
npm run dev
```
Navigate to `http://localhost:3000` in your web browser.

---

## 🧪 Verification & Testing
Run backend unit & integration tests:
```bash
python -m pytest backend/tests
```
