import os
import sys
import uvicorn

if __name__ == "__main__":
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(backend_dir, ".."))
    
    for path in [project_root, backend_dir]:
        if path not in sys.path:
            sys.path.insert(0, path)

    print("[INFO] Starting CodePilot AI FastAPI Backend Server on http://127.0.0.1:8000...")
    try:
        uvicorn.run(
            "backend.main:app", host="127.0.0.1", port=8000, reload=True,
            reload_excludes=["backend/workspaces/*", "*.db"],
        )
    except KeyboardInterrupt:
        print("\n[INFO] CodePilot AI Backend Server stopped gracefully.")
