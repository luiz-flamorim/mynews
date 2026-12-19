"""Guardian: blocks secrets and personal data from entering git.

    python tools/guardian.py            # check what's staged for the next commit (used by the git hook)
    python tools/guardian.py --all      # check every tracked file + new files git would pick up

Runs automatically before every commit through .githooks/pre-commit.
Standard library only. Rules: tools/guardian_rules.toml (generic, tracked) and
config/guardian.local.toml (your personal words, private).

To allow one line that is a false alarm, add the marker "guardian: allow" to it.
Exit code: 0 = clean, 1 = problems found (the commit is blocked).
"""

from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = ROOT / "tools" / "guardian_rules.toml"
LOCAL = ROOT / "config" / "guardian.local.toml"
ALLOW_MARKER = "guardian: allow"


@dataclass
class Finding:
    path: str
    line: int          # 0 = the file itself
    kind: str
    excerpt: str


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def load_rules() -> dict:
    rules = tomllib.loads(RULES.read_text(encoding="utf-8"))
    rules["personal_terms"] = []
    if LOCAL.exists():
        local = tomllib.loads(LOCAL.read_text(encoding="utf-8"))
        rules["personal_terms"] = [t for t in local.get("personal_terms", []) if t.strip()]
    rules["compiled"] = [(name, re.compile(rx)) for name, rx in rules["patterns"]]
    return rules


def matches(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, p) or fnmatch.fnmatch(Path(path).name, p) for p in patterns)


def mask(text: str) -> str:
    """Show enough to find the problem without printing the whole secret again."""
    text = text.strip()
    return text if len(text) <= 12 else text[:6] + "…" + text[-3:]


def scan_text(path: str, text: str, rules: dict) -> list[Finding]:
    findings = []
    terms = [t.lower() for t in rules["personal_terms"]]
    allowed_domains = tuple(d.lower() for d in rules.get("allowed_email_domains", []))
    for number, line in enumerate(text.splitlines(), start=1):
        if ALLOW_MARKER in line:
            continue
        for name, rx in rules["compiled"]:
            for m in rx.finditer(line):
                if name == "email address" and m.group(0).lower().split("@")[1].endswith(allowed_domains):
                    continue
                findings.append(Finding(path, number, name, mask(m.group(0))))
        lower = line.lower()
        for term in terms:
            if term.lower() in lower:
                findings.append(Finding(path, number, "personal term (config/guardian.local.toml)", mask(term)))
    return findings


def staged_files() -> list[str]:
    out = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    return [p for p in out.split("\0") if p]


def staged_text(path: str) -> str | None:
    data = subprocess.run(["git", "show", f":{path}"], cwd=ROOT, capture_output=True).stdout
    return None if b"\0" in data[:8000] else data.decode("utf-8", errors="replace")


def all_files() -> list[str]:
    out = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return [p for p in out.split("\0") if p and (ROOT / p).is_file()]


def disk_text(path: str) -> str | None:
    data = (ROOT / path).read_bytes()
    return None if b"\0" in data[:8000] else data.decode("utf-8", errors="replace")


def check(paths: list[str], read, rules: dict) -> list[Finding]:
    findings = []
    for path in paths:
        if matches(path, rules["forbidden_paths"]) and not matches(path, rules.get("allowed_paths", [])):
            findings.append(Finding(path, 0, "private file (must stay git-ignored)", path))
            continue
        if matches(path, rules.get("skip_content", [])):
            continue
        text = read(path)
        if text is not None:
            findings.extend(scan_text(path, text, rules))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="guardian", description="Block secrets and personal data from git.")
    parser.add_argument("--all", action="store_true", help="check all tracked and new files, not just staged ones")
    args = parser.parse_args(argv)

    rules = load_rules()
    if args.all:
        paths, read, scope = all_files(), disk_text, "tracked and new files"
    else:
        paths, read, scope = staged_files(), staged_text, "staged files"

    findings = check(paths, read, rules)
    if not LOCAL.exists():
        print("guardian: note: no config/guardian.local.toml, so personal words aren't checked.\n"
              "          Create it: cp config/examples/guardian.local.example.toml config/guardian.local.toml")

    if not findings:
        print(f"guardian: OK, {len(paths)} {scope} checked, nothing harmful found.")
        return 0

    print(f"guardian: BLOCKED, {len(findings)} problem(s) in {scope}:\n")
    for f in findings:
        where = f.path if f.line == 0 else f"{f.path}:{f.line}"
        print(f"  {where}\n      {f.kind}: {f.excerpt}")
    print("\nFix: remove the value (secrets belong in config/settings.toml, which is git-ignored),\n"
          "     unstage private files (git restore --staged <file>) and add them to .gitignore.\n"
          "     False alarm? Add 'guardian: allow' to that line.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
