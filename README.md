# repo-health

**A medical checkup for your repo.** One command, an A–F grade, actionable recommendations.

## Installation

```bash
# Clone the repo
git clone https://github.com/kriskimmerle/repo-health.git
cd repo-health

# Or just grab the single file
curl -O https://raw.githubusercontent.com/kriskimmerle/repo-health/main/repo_health.py
chmod +x repo_health.py
```

No dependencies to install — pure Python stdlib.

## Usage

```bash
# Check current directory
repo-health

# Check a specific repo
repo-health /path/to/project

# Fail CI if grade is below B
repo-health --min-grade B

# JSON output
repo-health --json
```

## Example Output

```
============================================================
🏥  REPO HEALTH: 🔵 B  (80/100 pts, 80%)
    my-project
============================================================

  ✅ README                  (15/15)  README.md: 120 lines, 8 sections
  ✅ License                 (10/10)  LICENSE present
  ✅ .gitignore                (5/5)  12 entries
  ✅ CI Config               (10/10)  Found .github/workflows/ with 2 workflow(s)
  ✅ Tests                   (15/15)  Found: tests/
  ✅ Dependencies            (10/10)  Found: requirements.txt, pyproject.toml
  ✅ No Secrets              (15/15)  .env is gitignored ✓
  ✅ Activity                (10/10)  Last commit 2 day(s) ago
  ❌ Changelog                 (0/5)  No CHANGELOG
     💡 Add a CHANGELOG.md (try: commitlog)
  ❌ Contributing Guide        (0/5)  No CONTRIBUTING guide
     💡 Add CONTRIBUTING.md for open-source projects

------------------------------------------------------------

📋 Top recommendations:
   → Add a CHANGELOG.md (try: commitlog)
   → Add CONTRIBUTING.md for open-source projects
```

## What It Checks

| Check | Points | What it looks for |
|-------|--------|-------------------|
| README | 15 | Exists, has substance (10+ lines), has sections (3+ headings) |
| License | 10 | LICENSE / LICENCE / COPYING file |
| .gitignore | 5 | Exists with 3+ entries |
| CI Config | 10 | GitHub Actions, GitLab CI, CircleCI, Jenkins, Travis |
| Tests | 15 | tests/ directory, test_*.py files, pytest.ini, tox.ini |
| Dependencies | 10 | requirements.txt, pyproject.toml, package.json, go.mod, etc. |
| No Secrets | 15 | No .env, private keys, credentials.json; .env in .gitignore |
| Activity | 10 | Recent commits (full points if < 30 days) |
| Changelog | 5 | CHANGELOG.md or equivalent |
| Contributing | 5 | CONTRIBUTING.md |

## Grading

| Grade | Score |
|-------|-------|
| 🟢 A | 90–100% |
| 🔵 B | 80–89% |
| 🟡 C | 70–79% |
| 🟠 D | 60–69% |
| 🔴 F | < 60% |

## CI Integration

```yaml
- name: Health check
  run: python3 repo_health.py --min-grade B
```

Exits with code 1 if the grade is below the threshold.

## Requirements

- Python 3.6+
- A git repository (for activity check)
- Zero dependencies

## License

MIT
