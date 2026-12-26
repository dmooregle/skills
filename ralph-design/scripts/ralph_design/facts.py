"""Collect workspace facts. Does not choose the design."""

from __future__ import annotations

import json
import re
from pathlib import Path

NPM_PLACEHOLDER = 'echo "Error: no test specified"'

UI_PACKAGES = {
    "react",
    "react-dom",
    "vue",
    "svelte",
    "next",
    "nuxt",
    "@angular/core",
    "solid-js",
    "preact",
    "jquery",
}

UI_FILES = (
    "index.html",
    "public/index.html",
    "src/App.tsx",
    "src/App.jsx",
    "src/App.vue",
    "src/App.svelte",
    "src/main.tsx",
    "src/main.jsx",
)

AUTH_NAMES = {
    "passport",
    "jsonwebtoken",
    "jose",
    "next-auth",
    "@auth/core",
    "auth0",
    "@auth0/nextjs-auth0",
    "bcrypt",
    "bcryptjs",
    "argon2",
    "oauth",
    "openid-client",
    "clerk",
    "@clerk/nextjs",
    "firebase",
    "firebase-admin",
    "@supabase/supabase-js",
    "lucia",
    "iron-session",
    "express-session",
    "cookie-session",
    "flask-login",
    "flask_login",
    "python-jose",
    "passlib",
    "authlib",
    "oauthlib",
    "pyjwt",
    "django-allauth",
    "djangorestframework-simplejwt",
    "spring-security",
    "devise",
    "omniauth",
    "golang.org/x/oauth2",
    "github.com/golang-jwt/jwt",
    "jsonwebtoken",
}


def collect_facts(project: Path) -> dict:
    project = Path(project).resolve()
    language = _language(project)
    return {
        "project": str(project),
        "language": language,
        "test_command": _command(project, language),
        "ui_exists": _ui_exists(project),
        "auth_libraries": _auth_libraries(project),
        "e2e_harness": _e2e_harness(project),
    }


def _language(project: Path) -> str | None:
    if (project / "package.json").is_file():
        return "node"
    if (
        (project / "pyproject.toml").is_file()
        or (project / "requirements.txt").is_file()
        or (project / "setup.py").is_file()
    ):
        return "python"
    if (project / "go.mod").is_file():
        return "go"
    if (project / "Cargo.toml").is_file():
        return "rust"
    if list(project.glob("*.py")):
        return "python"
    return None


def _command(project: Path, language: str | None) -> str | None:
    package = project / "package.json"
    if package.is_file():
        try:
            data = json.loads(package.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        script = (data.get("scripts") or {}).get("test")
        if script and NPM_PLACEHOLDER not in script:
            if (project / "pnpm-lock.yaml").is_file():
                return "pnpm test"
            if (project / "yarn.lock").is_file():
                return "yarn test"
            return "npm test"
    if language == "python" and (
        (project / "pytest.ini").is_file()
        or (project / "pyproject.toml").is_file()
        or _has_python_tests(project)
    ):
        return "python -m pytest"
    if language == "go":
        return "go test ./..."
    if language == "rust":
        return "cargo test"
    makefile = project / "Makefile"
    if makefile.is_file() and re.search(
        r"^test:", makefile.read_text(encoding="utf-8", errors="ignore"), re.M
    ):
        return "make test"
    return None


def _has_python_tests(project: Path) -> bool:
    for pattern in ("test_*.py", "*_test.py"):
        if any(project.glob(pattern)) or any(project.glob(f"**/{pattern}")):
            return True
    return False


def _ui_exists(project: Path) -> bool:
    if any((project / name).is_file() for name in UI_FILES):
        return True
    if (project / "templates").is_dir() or (project / "views").is_dir():
        return True
    deps = _package_names(project)
    if deps & UI_PACKAGES:
        return True
    for pattern in ("*.tsx", "*.jsx", "*.vue", "*.svelte"):
        for path in project.glob(f"**/{pattern}"):
            rel = str(path.relative_to(project))
            if rel.startswith((".git/", "node_modules/", ".agents/")):
                continue
            return True
    return False


def _auth_libraries(project: Path) -> list[str]:
    found = set()
    for name in _package_names(project):
        lowered = name.lower()
        if lowered in AUTH_NAMES or any(token in lowered for token in AUTH_NAMES):
            found.add(name)
    for text in _dependency_texts(project):
        lowered = text.lower()
        for token in AUTH_NAMES:
            if token in lowered:
                found.add(token)
    return sorted(found)


def _package_names(project: Path) -> set[str]:
    names: set[str] = set()
    package = project / "package.json"
    if package.is_file():
        try:
            data = json.loads(package.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
            names.update((data.get(key) or {}).keys())
    return names


def _dependency_texts(project: Path) -> list[str]:
    texts = []
    for name in ("requirements.txt", "pyproject.toml", "go.mod", "Cargo.toml", "Pipfile"):
        path = project / name
        if path.is_file():
            texts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return texts


def _e2e_harness(project: Path) -> bool:
    names = (
        "playwright.config.ts",
        "playwright.config.js",
        "cypress.config.ts",
        "cypress.config.js",
        "wdio.conf.js",
        "wdio.conf.ts",
    )
    if any((project / name).is_file() for name in names):
        return True
    return (project / "e2e").is_dir() or (project / "tests" / "e2e").is_dir()
