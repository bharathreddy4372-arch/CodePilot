import logging
from typing import Dict, Any
from ..sandbox.docker_runner import sandbox_runner
from ..sandbox.languages import get_language_config
from ..services.file_manager import file_manager
from ..services.llm_service import llm_service, LLMUnavailableError

logger = logging.getLogger("CodePilot.Dependency")


class DependencyAgent:
    """
    Dependency Agent: Detects missing packages, runs the correct per-language package
    manager install command inside the sandbox, and updates the project's dependency
    manifest. The LLM (when configured) helps resolve the correct published package name;
    the sandbox call itself always runs regardless of whether an LLM is available.
    """
    def resolve_dependency(self, project_id: str, missing_package: str, existing_files: Dict[str, str],
                            language: str = "python") -> Dict[str, Any]:
        lang_cfg = get_language_config(language)
        install_template = lang_cfg["install_cmd"]
        manifest = lang_cfg["manifest_file"]

        pinned_package = self._resolve_package_name(missing_package, language)

        if not install_template:
            return {
                "command": None,
                "missing_package": pinned_package,
                "updated_file": None,
                "updated_content": None,
                "execution_result": {
                    "stdout": "",
                    "stderr": f"No ad-hoc package manager configured for {language}; add the dependency to {manifest} manually.",
                    "exit_code": 1,
                    "execution_time_ms": 0.0,
                },
            }

        cmd = install_template.format(pkg=pinned_package)
        exec_res = sandbox_runner.execute_command(project_id, cmd, language=language, allow_network=True)

        updated_content = self._patch_manifest(project_id, manifest, existing_files.get(manifest, ""), pinned_package)

        return {
            "command": cmd,
            "missing_package": pinned_package,
            "updated_file": manifest,
            "updated_content": updated_content,
            "execution_result": exec_res,
        }

    def _resolve_package_name(self, package: str, language: str) -> str:
        try:
            system_prompt = (
                f"You resolve the correct, currently-published package/module name for a {language} project "
                "given a hint extracted from an import error. If the hint already looks correct, return it as-is. "
                'Respond with ONLY JSON: {"package": "exact-install-name"}.'
            )
            result = llm_service.query_json(system_prompt, f"Missing import/package hint: {package}")
            resolved = result.get("package")
            if resolved and isinstance(resolved, str):
                return resolved.strip()
        except LLMUnavailableError:
            pass
        except Exception as e:
            logger.info(f"Dependency: LLM package-name resolution skipped ({e})")
        return package

    def _patch_manifest(self, project_id: str, manifest: str, existing_content: str, package: str) -> str:
        if manifest == "requirements.txt":
            if package in existing_content:
                return existing_content
            return (existing_content.strip() + f"\n{package}\n").strip() + "\n"
        if manifest == "package.json":
            # `npm install` mutates package.json inside the sandbox volume directly.
            return file_manager.read_file_from_disk(project_id, manifest) or existing_content or "{}"
        # go.mod / Cargo.toml / composer.json / Gemfile / *.csproj are mutated on disk by the
        # install command itself (via the sandbox volume mount) — read back the real result
        # instead of writing a stale copy over it.
        disk_content = file_manager.read_file_from_disk(project_id, manifest)
        return disk_content or existing_content

dependency_agent = DependencyAgent()
