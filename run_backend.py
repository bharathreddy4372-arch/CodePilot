import os
import sys
import uvicorn

if __name__ == "__main__":
    project_root = os.path.dirname(os.path.abspath(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    print("[INFO] Starting CodePilot AI FastAPI Backend Server on http://127.0.0.1:8000...")
    try:
        # Exclude generated project workspaces from the reload watch — agents write files
        # there constantly while a task runs, and without this every write triggers a full
        # server reload mid-pipeline (each write pauses the running task for several seconds).
        uvicorn.run(
            "backend.main:app", host="127.0.0.1", port=8000, reload=True,
            reload_excludes=["backend/workspaces/*", "*.db"],
        )
    except KeyboardInterrupt:
        print("\n[INFO] CodePilot AI Backend Server stopped gracefully.")
