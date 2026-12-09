"""Auto-sync all public non-fork repositories into README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USERNAME = "Dineswarkumar"
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
START_MARKER = "<!-- ALL-REPOS:START -->"
END_MARKER = "<!-- ALL-REPOS:END -->"

EXCLUDE_REPOS = {
    USERNAME,
    "Ai-resume-analyzer-maker-",
}

# Local or explicit logo overrides
LOGO_OVERRIDES = {
    "Orbit-Island": "./assets/orbit-logo.jpg",
}

# Curated metadata for existing repos lacking GitHub About/homepage fields
CUSTOM_META = {
    "Orbit-Island": {
        "focus": "Windows 11 Dynamic Island overlay",
        "stack": "Rust · Tauri 2 · React · TS",
        "emoji": "🪐",
    },
    "Text-correction-for-Telugu": {
        "focus": "Telugu & Tenglish transliteration + Seq2Seq LSTM spelling correction",
        "stack": "Python · PyTorch · IndicNLP · Streamlit",
        "emoji": "🧠",
    },
    "CityFlow-hackathon": {
        "focus": "Urban traffic flow & incident analysis",
        "stack": "LightGBM · NetworkX · PyDeck",
        "emoji": "🚦",
    },
    "spam_message_detector": {
        "focus": "English, Hinglish & Indian-language SMS scam checker",
        "stack": "Python · NLP · FastAPI",
        "live": "https://spam-message-detector-mk6g.onrender.com/",
        "emoji": "🛡️",
    },
    "Edit_studio_manager": {
        "focus": "Local-first media editor & YuNet face-blur tool",
        "stack": "FastAPI · OpenCV · ONNX · JS",
        "emoji": "🎬",
    },
    "smart-study-flow-": {
        "focus": "Timetable, tasks, and study tracker (Web + Android)",
        "stack": "React 19 · TS · Capacitor",
        "live": "https://studyzflow.vercel.app/",
        "emoji": "🎓",
    },
    "Hostel-Management-system-": {
        "focus": "Hostel & campus management app for 700+ users",
        "stack": "Next.js 14 · TS · Tailwind",
        "live": "https://hostel-management-system-ml8f.onrender.com/",
        "emoji": "🏨",
    },
    "portfolio": {
        "focus": "Personal developer portfolio",
        "stack": "React · TypeScript · Vite",
        "live": "https://portfolio-8c5y.onrender.com",
        "emoji": "🌐",
    },
    "school-management-system": {
        "focus": "Student, teacher, and admin portal",
        "stack": "PHP · MySQL · HTML/CSS",
        "emoji": "🏫",
    },
    "Furry_cart": {
        "focus": "Pet store web app with auth and cart",
        "stack": "PHP · MySQL · JS",
        "emoji": "🐾",
    },
}

IMAGE_EXTENSIONS = (".svg", ".png", ".jpg", ".jpeg", ".webp")
SEARCH_DIRS = ("", "assets", "public", "app/public")


def github_get(url: str) -> object | None:
    """Perform an authenticated GitHub API GET request and return parsed JSON."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-sync",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        return None


def find_repo_logo(repo_name: str, default_branch: str) -> str | None:
    """Locate a logo image inside a repository and return a HEAD raw URL."""
    if repo_name in LOGO_OVERRIDES:
        return LOGO_OVERRIDES[repo_name]

    candidates: list[tuple[int, str]] = []
    for folder in SEARCH_DIRS:
        suffix = f"/{folder}" if folder else ""
        url = (
            f"https://api.github.com/repos/{USERNAME}/{repo_name}/contents{suffix}"
            f"?ref={urllib.parse.quote(default_branch)}"
        )
        items = github_get(url)
        if not isinstance(items, list):
            continue

        for item in items:
            if item.get("type") != "file":
                continue
            name = str(item.get("name", ""))
            lower = name.lower()
            if not lower.endswith(IMAGE_EXTENSIONS):
                continue
            if "logo" in lower:
                score = 0
            elif "icon" in lower:
                score = 1
            else:
                continue
            path = str(item.get("path", name))
            candidates.append((score, path))

    if not candidates:
        return None

    candidates.sort(key=lambda pair: (pair[0], len(pair[1])))
    best_path = urllib.parse.quote(candidates[0][1], safe="/")
    return f"https://raw.githubusercontent.com/{USERNAME}/{repo_name}/HEAD/{best_path}"


def format_cell_text(text: str, max_len: int = 72) -> str:
    """Normalize text for Markdown table cells."""
    cleaned = " ".join(text.replace("|", "\\|").split())
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1].rstrip() + "…"
    return cleaned


def build_table(repos: list[dict]) -> str:
    """Render the Markdown directory block for all public repositories."""
    lines = [
        f"> All **{len(repos)}** public repositories (auto-synced via GitHub Actions).",
        "",
        "| Logo | Repository | Description | Stack | Link |",
        "| :---: | :--- | :--- | :--- | :---: |",
    ]

    for repo in repos:
        name = repo["name"]
        meta = CUSTOM_META.get(name, {})
        default_branch = repo.get("default_branch") or "main"
        logo_url = find_repo_logo(name, default_branch)

        if logo_url:
            logo_cell = f'<img src="{logo_url}" width="22" height="22" alt="{name}" />'
        else:
            logo_cell = meta.get("emoji", "📦")

        focus = meta.get("focus") or repo.get("description") or "Software & ML project"
        focus = format_cell_text(focus)

        stack = meta.get("stack")
        if not stack:
            topics = [t for t in (repo.get("topics") or [])[:3]]
            lang = repo.get("language")
            parts = ([lang] if lang else []) + [t for t in topics if t.lower() != (lang or "").lower()]
            stack = " · ".join(parts[:3]) if parts else "Code"
        stack = format_cell_text(stack, max_len=40)

        repo_url = repo["html_url"]
        live_url = meta.get("live") or (repo.get("homepage") or "").strip()
        links = f"[Open]({repo_url})"
        if live_url.startswith(("http://", "https://")):
            links += f" · [Live]({live_url})"

        lines.append(
            f"| {logo_cell} | [**{name}**]({repo_url}) | {focus} | {stack} | {links} |"
        )

    return "\n".join(lines)


def main() -> None:
    """Fetch repositories and update the ALL-REPOS block in README.md."""
    raw_repos = github_get(
        f"https://api.github.com/users/{USERNAME}/repos?sort=updated&per_page=100"
    )
    if not isinstance(raw_repos, list):
        raise SystemExit("Failed to fetch repositories from GitHub API.")

    filtered = [
        r
        for r in raw_repos
        if not r.get("fork")
        and not r.get("private")
        and r.get("name") not in EXCLUDE_REPOS
    ]

    # Keep curated projects in order first, then any newly created repos newest-first
    priority = list(CUSTOM_META.keys())
    filtered.sort(key=lambda r: r.get("updated_at", ""), reverse=True)
    filtered.sort(
        key=lambda r: (
            0 if r["name"] in priority else 1,
            priority.index(r["name"]) if r["name"] in priority else 0,
        )
    )

    readme = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        f"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        re.DOTALL,
    )
    if not pattern.search(readme):
        raise SystemExit(f"Markers {START_MARKER} / {END_MARKER} not found in README.md.")

    replacement = f"{START_MARKER}\n{build_table(filtered)}\n{END_MARKER}"
    updated = pattern.sub(replacement, readme, count=1)

    if updated != readme:
        README_PATH.write_text(updated, encoding="utf-8")
        print(f"Updated README.md with {len(filtered)} repositories.")
    else:
        print("README.md is already up to date.")


if __name__ == "__main__":
    main()
