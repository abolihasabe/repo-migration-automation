# Automated Bitbucket → GitHub Enterprise Repository Migration CLI

[![CI](https://github.com/abolihasabe/repo-migration-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/abolihasabe/repo-migration-automation/actions/workflows/ci.yml)

Dependency-free **Python 3** automation CLI designed to migrate **100+ repositories** from Bitbucket to GitHub Enterprise with **branch protection parity**, **`CODEOWNERS` enforcement**, **dry-run safety**, and structured audit logging — reducing per-repository migration effort from ~1 day of manual steps to **under 5 minutes**.

> **Note:** Sanitized reference implementation written from scratch — zero employer code, credentials, or internal URLs.

---

## Features

- **Dry-run by default** (`--dry-run`) so teams can validate manifests and payloads before executing changes
- **JSON manifest driven** (`repos.example.json`) supporting batch migrations with per-repo default branch & reviewer counts
- **Branch protection payload generator** enforcing PR reviews, `CODEOWNERS`, status checks, and linear history
- **Zero external dependencies** — runs anywhere with Python 3.9+ and `git`
- **Unit-tested** with Python's standard `unittest` suite

---

## Usage

### 1. Preview Migration (Dry-Run)
```bash
python3 migrate_repos.py --manifest repos.example.json --dry-run
```

### 2. Execute Migration
```bash
export GITHUB_TOKEN="<your-ghe-token>"
export GITHUB_API_URL="https://api.github.com"   # or https://ghe.example.com/api/v3
python3 migrate_repos.py --manifest repos.example.json --target-org my-enterprise-org
```

### 3. Run Unit Tests
```bash
python3 -m unittest discover -s tests -v
```

---

## Author

**Aboli Hasabe** — DevOps Architect & Technical Leader (`10+ Years` · AWS · Azure · GCP · Platform Engineering & Automation)  
[LinkedIn](https://www.linkedin.com/in/abolihasabe/) · [ahasabe02@gmail.com](mailto:ahasabe02@gmail.com)
