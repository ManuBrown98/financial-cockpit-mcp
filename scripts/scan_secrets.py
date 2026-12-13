"""Tiny secret scanner for this repo (working tree + full git history).

Complements gitleaks in CI. Exits 1 if anything that looks like a credential is found.
"""
import re
import subprocess
import sys

PATTERNS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "aws key": r"AKIA[0-9A-Z]{16}",
    "github token": r"gh[pousr]_[A-Za-z0-9]{30,}",
    "openai/anthropic key": r"sk-(?:ant-|proj-)?[A-Za-z0-9_\-]{20,}",
    "google api key": r"AIza[0-9A-Za-z_\-]{35}",
    "slack token": r"xox[baprs]-[A-Za-z0-9\-]{10,}",
    "x bearer token": r"AAAAAAAAAAAAAAAAAAAAA[A-Za-z0-9%]{30,}",
    "cloudflare token": r"(?i)cf[_-]?api[_-]?token\s*[=:]\s*['\"]?[A-Za-z0-9_\-]{30,}",
    "generic assignment": r"(?i)(?:secret|password|api_key|apikey|token)\s*[=:]\s*['\"][A-Za-z0-9_\-/+]{24,}['\"]",
}
ALLOW = {"fake-token", "test-token", "replace-me"}


def scan(text, where):
    hits = []
    for name, pat in PATTERNS.items():
        for m in re.finditer(pat, text):
            if not any(a in m.group(0) for a in ALLOW):
                hits.append(f"{where}: {name}: {m.group(0)[:12]}...")
    return hits


def main():
    blobs = subprocess.run(["git", "rev-list", "--all", "--objects"], capture_output=True, text=True).stdout.split()
    hits = []
    shas = [b for b in blobs if re.fullmatch(r"[0-9a-f]{40}", b)]
    for sha in shas:
        kind = subprocess.run(["git", "cat-file", "-t", sha], capture_output=True, text=True).stdout.strip()
        if kind == "blob":
            data = subprocess.run(["git", "cat-file", "-p", sha], capture_output=True).stdout
            hits += scan(data.decode("utf-8", "ignore"), f"history blob {sha[:8]}")
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True).stdout.split("\n")
    for f in filter(None, files):
        if f == "scripts/scan_secrets.py":
            continue
        try:
            hits += scan(open(f, encoding="utf-8", errors="ignore").read(), f)
        except OSError:
            pass
    hits = [h for h in hits if "scan_secrets" not in h]
    print("\n".join(hits) if hits else f"OK: no secrets found ({len(shas)} git objects + working tree)")
    sys.exit(1 if hits else 0)


if __name__ == "__main__":
    main()
