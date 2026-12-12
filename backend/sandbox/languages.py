from typing import Dict, List, TypedDict, Optional


class LanguageConfig(TypedDict):
    docker_image: str
    install_cmd: Optional[str]  # "{pkg}" placeholder; None if there's no ad-hoc package installer
    manifest_file: Optional[str]
    run_cmd: str
    test_cmd: str
    extensions: List[str]


DEFAULT_LANGUAGE = "python"

# Single source of truth for per-language sandboxing — replaces the scattered .py/package.json
# sniffing that used to be duplicated across the orchestrator, tester, dependency agent, and
# project importer. Every one of the 12 languages named in the spec is covered; test/run
# commands are deliberately simple conventions the Coder agent is prompted to follow.
LANGUAGES: Dict[str, LanguageConfig] = {
    "python": {
        "docker_image": "python:3.12-slim",
        "install_cmd": "pip install {pkg}",
        "manifest_file": "requirements.txt",
        "run_cmd": "python main.py",
        "test_cmd": "pytest",
        "extensions": [".py"],
    },
    "javascript": {
        "docker_image": "node:20-alpine",
        "install_cmd": "npm install {pkg}",
        "manifest_file": "package.json",
        "run_cmd": "npm start",
        "test_cmd": "npm test",
        "extensions": [".js", ".jsx"],
    },
    "typescript": {
        "docker_image": "node:20-alpine",
        "install_cmd": "npm install {pkg}",
        "manifest_file": "package.json",
        "run_cmd": "npm start",
        "test_cmd": "npm test",
        "extensions": [".ts", ".tsx"],
    },
    "go": {
        "docker_image": "golang:1.22-alpine",
        "install_cmd": "go get {pkg}",
        "manifest_file": "go.mod",
        "run_cmd": "go run .",
        "test_cmd": "go test ./...",
        "extensions": [".go"],
    },
    "rust": {
        "docker_image": "rust:1.77-slim",
        "install_cmd": "cargo add {pkg}",
        "manifest_file": "Cargo.toml",
        "run_cmd": "cargo run",
        "test_cmd": "cargo test",
        "extensions": [".rs"],
    },
    "java": {
        "docker_image": "eclipse-temurin:21-jdk",
        "install_cmd": None,  # Maven deps are declared in pom.xml, not installed ad hoc
        "manifest_file": "pom.xml",
        "run_cmd": "mvn -q compile exec:java",
        "test_cmd": "mvn test",
        "extensions": [".java"],
    },
    "csharp": {
        "docker_image": "mcr.microsoft.com/dotnet/sdk:8.0",
        "install_cmd": "dotnet add package {pkg}",
        "manifest_file": "app.csproj",
        "run_cmd": "dotnet run",
        "test_cmd": "dotnet test",
        "extensions": [".cs"],
    },
    "cpp": {
        "docker_image": "gcc:13",
        "install_cmd": None,
        "manifest_file": "Makefile",
        "run_cmd": "make run",
        "test_cmd": "make test",
        "extensions": [".cpp", ".cc", ".hpp", ".hh"],
    },
    "c": {
        "docker_image": "gcc:13",
        "install_cmd": None,
        "manifest_file": "Makefile",
        "run_cmd": "make run",
        "test_cmd": "make test",
        "extensions": [".c", ".h"],
    },
    "php": {
        "docker_image": "php:8.3-cli",
        "install_cmd": "composer require {pkg}",
        "manifest_file": "composer.json",
        "run_cmd": "php index.php",
        "test_cmd": "phpunit",
        "extensions": [".php"],
    },
    "ruby": {
        "docker_image": "ruby:3.3-slim",
        "install_cmd": "gem install {pkg}",
        "manifest_file": "Gemfile",
        "run_cmd": "ruby main.rb",
        "test_cmd": "rspec",
        "extensions": [".rb"],
    },
    "kotlin": {
        "docker_image": "eclipse-temurin:21-jdk",
        "install_cmd": None,
        "manifest_file": "pom.xml",
        "run_cmd": "mvn -q compile exec:java",
        "test_cmd": "mvn test",
        "extensions": [".kt", ".kts"],
    },
    "swift": {
        "docker_image": "swift:5.10",
        "install_cmd": None,
        "manifest_file": "Package.swift",
        "run_cmd": "swift run",
        "test_cmd": "swift test",
        "extensions": [".swift"],
    },
}

_EXT_TO_LANGUAGE = {ext: lang for lang, cfg in LANGUAGES.items() for ext in cfg["extensions"]}


def get_language_config(language: Optional[str]) -> LanguageConfig:
    return LANGUAGES.get((language or "").lower(), LANGUAGES[DEFAULT_LANGUAGE])


def detect_language_from_paths(paths: List[str]) -> str:
    """Best-effort language detection from a file list, used only where a Project record
    isn't available yet (e.g. zip import before the language field is set)."""
    counts: Dict[str, int] = {}
    for p in paths:
        for ext, lang in _EXT_TO_LANGUAGE.items():
            if p.endswith(ext):
                counts[lang] = counts.get(lang, 0) + 1
                break
    if not counts:
        return DEFAULT_LANGUAGE
    return max(counts, key=counts.get)
