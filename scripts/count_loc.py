"""Measure actual first-party meaningful LOC excluding dependencies, venvs, builds, and caches."""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {
    "node_modules", ".git", ".venv", "venv", "dist", "build",
    "__pycache__", ".pytest_cache", "coverage", "playwright-report", "test-results",
}
EXT_LANG = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TSX / React",
    ".js": "JavaScript",
    ".jsx": "JSX",
    ".css": "CSS",
    ".html": "HTML",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".md": "Markdown",
    ".mako": "Mako",
    ".ini": "INI",
    ".json": "JSON",
}


def count_file(path: Path) -> tuple[int, int, int]:
    total = code = blank = 0
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        total += 1
        stripped = line.strip()
        if not stripped:
            blank += 1
        elif stripped.startswith("#") or stripped.startswith("//"):
            continue
        else:
            code += 1
    return total, code, blank


def main() -> None:
    by_lang: dict[str, dict[str, int]] = defaultdict(lambda: {"files": 0, "code": 0, "blank": 0, "total": 0})
    buckets = defaultdict(int)

    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        if p.name == "package-lock.json":
            continue
        lang = EXT_LANG.get(p.suffix.lower())
        if not lang:
            continue
        t, c, b = count_file(p)
        by_lang[lang]["files"] += 1
        by_lang[lang]["code"] += c
        by_lang[lang]["blank"] += b
        by_lang[lang]["total"] += t

        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        if rel.startswith("backend/tests/") or rel.startswith("frontend/src/test/") or rel.startswith("frontend/e2e/"):
            buckets["tests"] += c
        elif "ml_engine" in rel or "/ml.py" in rel or "analytics" in rel or "reports" in rel:
            buckets["ml_and_analytics"] += c
        elif rel.startswith("backend/"):
            buckets["backend"] += c
        elif rel.startswith("frontend/"):
            buckets["frontend"] += c
        else:
            buckets["infra_and_docs"] += c

    summary = {
        "total_code_loc": sum(v["code"] for v in by_lang.values()),
        "source_code_loc_excl_json_md": sum(v["code"] for k, v in by_lang.items() if k not in {"JSON", "Markdown"}),
        "buckets": dict(buckets),
        "by_language": dict(sorted(by_lang.items(), key=lambda x: x[1]["code"], reverse=True)),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
