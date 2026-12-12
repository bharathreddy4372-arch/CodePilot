import os
import zipfile
import io
import datetime
from sqlalchemy.orm import Session
from ..models import Project, ProjectFile
from ..config import settings
from ..sandbox.languages import LANGUAGES, detect_language_from_paths
from .file_manager import file_manager


class ProjectImporter:
    """
    Project Importer: Unpacks uploaded project.zip files, inspects codebase structure and
    language, and imports files into CodePilot AI.
    """
    def import_zip(self, db: Session, zip_bytes: bytes, project_name: str = None) -> Project:
        proj_id = f"proj_import_{int(datetime.datetime.utcnow().timestamp()*1000)}"
        project_dir = os.path.join(settings.WORKSPACES_DIR, proj_id)
        os.makedirs(project_dir, exist_ok=True)

        # Unpack zip file into workspace sandbox, rejecting entries that would escape it
        # (zip-slip protection — a malicious archive with "../" path segments could otherwise
        # write files outside project_dir).
        abs_project_dir = os.path.abspath(project_dir)
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            for member in zf.infolist():
                member_path = os.path.abspath(os.path.join(project_dir, member.filename))
                if not (member_path == abs_project_dir or member_path.startswith(abs_project_dir + os.sep)):
                    raise ValueError(f"Rejected unsafe zip entry (path traversal attempt): {member.filename}")
            zf.extractall(project_dir)

        # Inspect codebase structure
        files_found = file_manager.get_project_file_tree(proj_id)
        file_paths = [f["path"] for f in files_found]

        language = detect_language_from_paths(file_paths) if file_paths else "python"
        framework = {
            "python": "fastapi",
            "javascript": "express",
            "typescript": "express",
            "go": "gin",
            "rust": "actix",
            "java": "spring",
            "kotlin": "spring",
            "csharp": "aspnet",
            "php": "laravel",
            "ruby": "rails",
        }.get(language, language)

        name = project_name or f"Imported {language.title()} Repository"
        description = f"Autonomous project imported from project.zip ({len(files_found)} files detected)."

        new_proj = Project(
            id=proj_id,
            user_id="user_default",
            name=name,
            description=description,
            language=language,
            framework=framework
        )
        db.add(new_proj)
        db.commit()
        db.refresh(new_proj)

        # Sync unpacked files into database records
        for f_info in files_found:
            rel_path = f_info["path"]
            content = file_manager.read_file_from_disk(proj_id, rel_path)
            file_manager.update_project_file(db, proj_id, rel_path, content)

        return new_proj

project_importer = ProjectImporter()
