import os
import zipfile
import io
import datetime
from sqlalchemy.orm import Session
from ..models import ProjectFile, Project
from ..config import settings

class FileManager:
    def sync_file_to_disk(self, project_id: str, path: str, content: str):
        project_dir = os.path.join(settings.WORKSPACES_DIR, project_id)
        file_path = os.path.normpath(os.path.join(project_dir, path))

        # Ensure path stays within workspace sandbox
        if not file_path.startswith(os.path.abspath(project_dir)):
            raise ValueError("Path traversal attempt detected!")

        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

    def read_file_from_disk(self, project_id: str, path: str) -> str:
        project_dir = os.path.join(settings.WORKSPACES_DIR, project_id)
        file_path = os.path.normpath(os.path.join(project_dir, path))
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        return ""

    def update_project_file(self, db: Session, project_id: str, path: str, content: str, language: str = None) -> ProjectFile:
        file_rec = db.query(ProjectFile).filter(
            ProjectFile.project_id == project_id,
            ProjectFile.path == path
        ).first()

        if not language:
            language = self._guess_language(path)

        if file_rec:
            file_rec.content = content
            file_rec.version += 1
            file_rec.updated_at = datetime.datetime.utcnow()
        else:
            file_rec = ProjectFile(
                id=f"file_{int(datetime.datetime.utcnow().timestamp()*1000)}_{os.urandom(4).hex()}",
                project_id=project_id,
                path=path,
                content=content,
                language=language,
                version=1
            )
            db.add(file_rec)

        db.commit()
        db.refresh(file_rec)
        self.sync_file_to_disk(project_id, path, content)
        return file_rec

    def get_project_file_tree(self, project_id: str) -> list:
        project_dir = os.path.join(settings.WORKSPACES_DIR, project_id)
        if not os.path.exists(project_dir):
            return []

        tree = []
        for root, dirs, files in os.walk(project_dir):
            # Skip hidden directories like .git or __pycache__
            dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
            rel_root = os.path.relpath(root, project_dir)

            for file in files:
                if file.startswith("."):
                    continue
                rel_path = file if rel_root == "." else os.path.join(rel_root, file).replace("\\", "/")
                tree.append({
                    "path": rel_path,
                    "name": file,
                    "language": self._guess_language(file)
                })

        return tree

    def generate_zip(self, project_id: str) -> bytes:
        project_dir = os.path.join(settings.WORKSPACES_DIR, project_id)
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for root, dirs, files in os.walk(project_dir):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
                for file in files:
                    full_path = os.path.join(root, file)
                    arcname = os.path.relpath(full_path, project_dir)
                    zip_file.write(full_path, arcname)
        buffer.seek(0)
        return buffer.getvalue()

    def _guess_language(self, path: str) -> str:
        ext = os.path.splitext(path)[1].lower()
        mapping = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".tsx": "typescript",
            ".jsx": "javascript",
            ".json": "json",
            ".html": "html",
            ".css": "css",
            ".md": "markdown",
            ".sql": "sql",
            ".yml": "yaml",
            ".yaml": "yaml",
            ".sh": "shell",
            ".dockerfile": "dockerfile",
            # 12-language sandbox support
            ".go": "go",
            ".rs": "rust",
            ".java": "java",
            ".kt": "kotlin",
            ".kts": "kotlin",
            ".swift": "swift",
            ".rb": "ruby",
            ".php": "php",
            ".cs": "csharp",
            ".cpp": "cpp",
            ".cc": "cpp",
            ".hpp": "cpp",
            ".hh": "cpp",
            ".c": "c",
            ".h": "c",
        }
        if "Dockerfile" in path:
            return "dockerfile"
        return mapping.get(ext, "plaintext")

file_manager = FileManager()
