"""Accurate first-party LOC counter excluding dependencies, build outputs, caches, and datasets."""

from collections import defaultdict
from pathlib import Path

EXCLUDE_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache",
    ".ruff_cache", "dist", "build", "coverage", "htmlcov", "playwright-report",
    "test-results", "storage", "artifacts", "datasets",
}
EXTENSIONS = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript/JSX",
    ".js": "JavaScript",
    ".css": "CSS",
    ".html": "HTML",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".md": "Markdown",
    ".sql": "SQL",
    ".toml": "TOML",
}


def count_lines(path: Path) -> tuple[int, int]:
    code = 0
    total = 0
    try:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            total += 1
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and not stripped.startswith("//"):
                code += 1
    except OSError:
        return 0, 0
    return code, total


def main() -> None:
    root = Path(".")
    by_area: dict[str, int] = defaultdict(int)
    by_lang: dict[str, int] = defaultdict(int)
    total_code = 0
    total_files = 0

    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDE_DIRS for part in path.parts):
            continue
        if path.name == "package-lock.json":
            continue
        lang = EXTENSIONS.get(path.suffix.lower())
        if not lang:
            continue
        code, _ = count_lines(path)
        area = path.parts[0] if len(path.parts) > 1 else "root"
        if area == "backend" and len(path.parts) > 1 and path.parts[1] == "tests":
            area = "backend/tests"
        by_area[area] += code
        by_lang[lang] += code
        total_code += code
        total_files += 1

    print(f"First-party files scanned: {total_files}")
    print(f"Total non-blank/non-comment LOC: {total_code}")
    print("\nBy Area:")
    for area, lines in sorted(by_area.items(), key=lambda x: x[1], reverse=True):
        print(f"  {area:22s} {lines:6d}")
    print("\nBy Language:")
    for lang, lines in sorted(by_lang.items(), key=lambda x: x[1], reverse=True):
        print(f"  {lang:22s} {lines:6d}")


if __name__ == "__main__":
    main()
