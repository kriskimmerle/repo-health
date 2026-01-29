#!/usr/bin/env python3
"""
repo-health — Project health score in one command.

Runs a battery of checks on your repo and produces an A–F grade
with actionable recommendations. Like a medical checkup for your code.

Zero dependencies.
"""

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


# ── Check framework ────────────────────────────────────────────────────────

@dataclass
class CheckResult:
    name: str
    passed: bool
    points: int          # max points for this check
    earned: int          # points earned
    detail: str = ""
    suggestion: str = ""


def run(cmd: List[str], cwd: str = ".") -> Optional[str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, check=True, cwd=cwd)
        return r.stdout.strip()
    except Exception:
        return None


# ── Individual checks ──────────────────────────────────────────────────────

def check_readme(root: str) -> CheckResult:
    """README exists and has substance."""
    for name in ["README.md", "README.rst", "README.txt", "README"]:
        p = Path(root) / name
        if p.exists():
            content = p.read_text(errors="ignore")
            lines = [l for l in content.splitlines() if l.strip()]
            if len(lines) >= 10:
                # Check for sections
                headings = [l for l in content.splitlines() if l.startswith("#")]
                if len(headings) >= 3:
                    return CheckResult("README", True, 15, 15, f"{name}: {len(lines)} lines, {len(headings)} sections")
                return CheckResult("README", True, 15, 10, f"{name}: {len(lines)} lines but few sections", "Add more sections (Install, Usage, etc.)")
            return CheckResult("README", True, 15, 5, f"{name} is thin ({len(lines)} lines)", "Expand with install, usage, and examples")
    return CheckResult("README", False, 15, 0, "No README found", "Create a README.md with project description, install, and usage")


def check_license(root: str) -> CheckResult:
    """LICENSE file exists."""
    for name in ["LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "COPYING"]:
        if (Path(root) / name).exists():
            return CheckResult("License", True, 10, 10, f"{name} present")
    return CheckResult("License", False, 10, 0, "No LICENSE file", "Add a LICENSE file (MIT is a safe default)")


def check_gitignore(root: str) -> CheckResult:
    """.gitignore exists."""
    if (Path(root) / ".gitignore").exists():
        content = (Path(root) / ".gitignore").read_text(errors="ignore")
        entries = [l for l in content.splitlines() if l.strip() and not l.startswith("#")]
        if len(entries) >= 3:
            return CheckResult(".gitignore", True, 5, 5, f"{len(entries)} entries")
        return CheckResult(".gitignore", True, 5, 3, f"Only {len(entries)} entries", "Add more ignore patterns")
    return CheckResult(".gitignore", False, 5, 0, "No .gitignore", "Create a .gitignore for your language/framework")


def check_ci(root: str) -> CheckResult:
    """CI configuration exists."""
    ci_paths = [
        ".github/workflows",
        ".gitlab-ci.yml",
        ".circleci",
        "Jenkinsfile",
        ".travis.yml",
        "azure-pipelines.yml",
    ]
    for cp in ci_paths:
        p = Path(root) / cp
        if p.exists():
            if p.is_dir():
                files = list(p.glob("*.yml")) + list(p.glob("*.yaml"))
                if files:
                    return CheckResult("CI Config", True, 10, 10, f"Found {cp}/ with {len(files)} workflow(s)")
            else:
                return CheckResult("CI Config", True, 10, 10, f"Found {cp}")
    return CheckResult("CI Config", False, 10, 0, "No CI configuration found", "Add GitHub Actions, GitLab CI, or similar")


def check_tests(root: str) -> CheckResult:
    """Test files or directories exist."""
    test_indicators = [
        "tests/", "test/", "spec/", "__tests__/",
        "test.py", "tests.py",
        "pytest.ini", "setup.cfg",  # pytest in setup.cfg
        "tox.ini",
    ]
    found = []
    for ti in test_indicators:
        p = Path(root) / ti
        if p.exists():
            found.append(ti)

    # Also scan for test_*.py or *_test.py files
    test_files = list(Path(root).rglob("test_*.py")) + list(Path(root).rglob("*_test.py"))
    test_files = [f for f in test_files if ".venv" not in str(f) and "node_modules" not in str(f)]

    if found or test_files:
        detail = f"Found: {', '.join(found)}" if found else f"Found {len(test_files)} test file(s)"
        return CheckResult("Tests", True, 15, 15, detail)
    return CheckResult("Tests", False, 15, 0, "No tests found", "Add a tests/ directory with test files")


def check_deps_file(root: str) -> CheckResult:
    """Dependency file exists."""
    dep_files = [
        "requirements.txt", "pyproject.toml", "setup.py", "setup.cfg",
        "Pipfile", "poetry.lock",
        "package.json", "go.mod", "Cargo.toml", "Gemfile",
    ]
    found = []
    for df in dep_files:
        if (Path(root) / df).exists():
            found.append(df)
    if found:
        return CheckResult("Dependencies", True, 10, 10, f"Found: {', '.join(found)}")
    return CheckResult("Dependencies", False, 10, 0, "No dependency file found", "Add requirements.txt, pyproject.toml, or equivalent")


def check_no_secrets(root: str) -> CheckResult:
    """Quick check for obvious secrets."""
    dangerous = [".env", "id_rsa", "id_ed25519", ".pem", "credentials.json"]
    found = []
    for d in dangerous:
        if (Path(root) / d).exists():
            found.append(d)

    # Check if .env is gitignored
    gitignore = Path(root) / ".gitignore"
    env_ignored = False
    if gitignore.exists():
        content = gitignore.read_text(errors="ignore")
        env_ignored = ".env" in content

    if found:
        return CheckResult("No Secrets", False, 15, 0, f"Dangerous files found: {', '.join(found)}", "Remove or .gitignore these files, use envguard to scan")
    if env_ignored:
        return CheckResult("No Secrets", True, 15, 15, ".env is gitignored ✓")
    return CheckResult("No Secrets", True, 15, 10, "No obvious secrets found", "Consider adding .env to .gitignore")


def check_recent_activity(root: str) -> CheckResult:
    """Check if repo has recent commits."""
    out = run(["git", "log", "-1", "--format=%aI"], cwd=root)
    if not out:
        return CheckResult("Activity", False, 10, 0, "No git history", "Initialize git and make commits")

    from datetime import datetime, timezone
    try:
        last = datetime.fromisoformat(out.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        days = (now - last).days

        if days <= 30:
            return CheckResult("Activity", True, 10, 10, f"Last commit {days} day(s) ago")
        elif days <= 180:
            return CheckResult("Activity", True, 10, 5, f"Last commit {days} days ago", "Consider if project needs updates")
        else:
            return CheckResult("Activity", False, 10, 2, f"Last commit {days} days ago", "Project may be abandoned")
    except Exception:
        return CheckResult("Activity", True, 10, 5, "Could not parse commit date")


def check_changelog(root: str) -> CheckResult:
    """CHANGELOG exists."""
    for name in ["CHANGELOG.md", "CHANGELOG.txt", "CHANGELOG", "CHANGES.md", "HISTORY.md"]:
        if (Path(root) / name).exists():
            return CheckResult("Changelog", True, 5, 5, f"{name} present")
    return CheckResult("Changelog", False, 5, 0, "No CHANGELOG", "Add a CHANGELOG.md (try: commitlog)")


def check_contributing(root: str) -> CheckResult:
    """CONTRIBUTING guide exists."""
    for name in ["CONTRIBUTING.md", "CONTRIBUTING.txt", "CONTRIBUTING"]:
        if (Path(root) / name).exists():
            return CheckResult("Contributing Guide", True, 5, 5, f"{name} present")
    return CheckResult("Contributing Guide", False, 5, 0, "No CONTRIBUTING guide", "Add CONTRIBUTING.md for open-source projects")


# ── Runner ─────────────────────────────────────────────────────────────────

ALL_CHECKS = [
    check_readme,
    check_license,
    check_gitignore,
    check_ci,
    check_tests,
    check_deps_file,
    check_no_secrets,
    check_recent_activity,
    check_changelog,
    check_contributing,
]


def compute_grade(pct: float) -> str:
    if pct >= 90: return "A"
    if pct >= 80: return "B"
    if pct >= 70: return "C"
    if pct >= 60: return "D"
    return "F"


def format_report(results: List[CheckResult], root: str) -> str:
    total_possible = sum(r.points for r in results)
    total_earned = sum(r.earned for r in results)
    pct = (total_earned / total_possible * 100) if total_possible else 0
    grade = compute_grade(pct)

    grade_colors = {"A": "🟢", "B": "🔵", "C": "🟡", "D": "🟠", "F": "🔴"}

    lines = [
        "",
        "=" * 60,
        f"🏥  REPO HEALTH: {grade_colors.get(grade, '')} {grade}  ({total_earned}/{total_possible} pts, {pct:.0f}%)",
        f"    {Path(root).resolve().name}",
        "=" * 60,
        "",
    ]

    for r in results:
        icon = "✅" if r.passed else "❌"
        pts = f"({r.earned}/{r.points})"
        lines.append(f"  {icon} {r.name:<22} {pts:>8}  {r.detail}")
        if r.suggestion:
            lines.append(f"     💡 {r.suggestion}")

    lines.append("")
    lines.append("-" * 60)

    suggestions = [r for r in results if r.suggestion and not r.passed]
    if suggestions:
        lines.append("")
        lines.append("📋 Top recommendations:")
        for r in suggestions[:5]:
            lines.append(f"   → {r.suggestion}")

    lines.append("")
    return "\n".join(lines)


# ── CLI ────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        prog="repo-health",
        description="Project health score — a medical checkup for your repo",
    )
    ap.add_argument("path", nargs="?", default=".", help="Path to repository root (default: .)")
    ap.add_argument("--json", action="store_true", help="Output as JSON")
    ap.add_argument("--min-grade", default=None, help="Fail if grade is below this (A/B/C/D)")

    args = ap.parse_args()
    root = args.path

    results = [check(root) for check in ALL_CHECKS]

    if args.json:
        import json
        data = [{
            "name": r.name, "passed": r.passed, "points": r.points,
            "earned": r.earned, "detail": r.detail, "suggestion": r.suggestion,
        } for r in results]
        total = sum(r.points for r in results)
        earned = sum(r.earned for r in results)
        pct = (earned / total * 100) if total else 0
        print(json.dumps({"grade": compute_grade(pct), "score": earned, "max": total, "pct": round(pct, 1), "checks": data}, indent=2))
    else:
        print(format_report(results, root))

    # Grade enforcement
    if args.min_grade:
        total = sum(r.points for r in results)
        earned = sum(r.earned for r in results)
        pct = (earned / total * 100) if total else 0
        grade = compute_grade(pct)
        grade_order = "FDCBA"
        if grade_order.index(grade) < grade_order.index(args.min_grade.upper()):
            print(f"❌ Grade {grade} is below minimum {args.min_grade.upper()}")
            sys.exit(1)


if __name__ == "__main__":
    main()
