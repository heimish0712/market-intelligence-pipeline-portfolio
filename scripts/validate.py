from __future__ import annotations

from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv"}
SKIP_FILES = {".env.example"}
BLOCKED_PATH_PARTS = {".ssh", ".gemini", ".config", ".cache", ".ipynb_checkpoints"}
BLOCKED_SUFFIXES = {".zip", ".pdf", ".xlsx", ".xls", ".pem", ".key"}

PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"),
    "Google API key": re.compile(r"AIza[0-9A-Za-z_-]{30,}"),
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Windows user path": re.compile(r"[A-Za-z]:\\Users\\[^\\\s]+"),
    "Unix home secret path": re.compile(r"/home/[^/\s]+/(?:\.ssh|\.config|\.gemini)"),
}


def main() -> int:
    findings: list[str] = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if any(part in BLOCKED_PATH_PARTS for part in rel.parts):
            findings.append(f"blocked path: {rel}")
            continue
        if path.is_dir():
            continue
        if path.suffix.lower() in BLOCKED_SUFFIXES:
            findings.append(f"blocked binary/private file: {rel}")
        if path.name == ".env":
            findings.append(f"real .env file: {rel}")
        if path.name in SKIP_FILES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in PATTERNS.items():
            if pattern.search(text):
                findings.append(f"{label}: {rel}")

    if findings:
        print("VALIDATION FAILED")
        for finding in findings:
            print(f" - {finding}")
        return 1
    print("VALIDATION OK: no blocked secrets/private artifacts detected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
