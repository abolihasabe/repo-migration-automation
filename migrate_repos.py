#!/usr/bin/env python3
"""Dependency-free CLI for automated Bitbucket -> GitHub Enterprise repo migrations."""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
LOG = logging.getLogger("repo-migrator")


@dataclass(frozen=True)
class RepoSpec:
    name: str
    source_url: str
    default_branch: str = "main"
    required_approvals: int = 2
    require_code_owners: bool = True
    visibility: str = "private"


def load_manifest(path: Path) -> list[RepoSpec]:
    """Parse and validate a JSON migration manifest."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not raw:
        raise ValueError("Manifest must be a non-empty JSON list of repository objects.")
    specs: list[RepoSpec] = []
    for entry in raw:
        if "name" not in entry or "source_url" not in entry:
            raise ValueError(f"Each entry requires 'name' and 'source_url': {entry}")
        specs.append(
            RepoSpec(
                name=entry["name"],
                source_url=entry["source_url"],
                default_branch=entry.get("default_branch", "main"),
                required_approvals=int(entry.get("required_approvals", 2)),
                require_code_owners=bool(entry.get("require_code_owners", True)),
                visibility=entry.get("visibility", "private"),
            )
        )
    return specs


def build_branch_protection_payload(spec: RepoSpec) -> dict[str, Any]:
    """Build GitHub REST API payload enforcing PR reviews, CODEOWNERS & linear history."""
    return {
        "required_status_checks": {"strict": True, "contexts": ["ci/build", "ci/test"]},
        "enforce_admins": True,
        "required_pull_request_reviews": {
            "dismiss_stale_reviews": True,
            "require_code_owner_reviews": spec.require_code_owners,
            "required_approving_review_count": spec.required_approvals,
        },
        "restrictions": None,
        "required_linear_history": True,
        "allow_force_pushes": False,
        "allow_deletions": False,
    }


def _github_request(api_url: str, token: str, method: str, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
    url = f"{api_url.rstrip('/')}/{endpoint.lstrip('/')}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body) if body else {}


def mirror_repository(source_url: str, target_url: str) -> None:
    """Mirror all branches and tags cleanly from source to target using git."""
    with tempfile.TemporaryDirectory(prefix="repo-migrate-") as tmpdir:
        bare_dir = Path(tmpdir) / "repo.git"
        subprocess.run(["git", "clone", "--mirror", source_url, str(bare_dir)], check=True)
        subprocess.run(["git", "-C", str(bare_dir), "push", "--mirror", target_url], check=True)


def migrate_repo(
    spec: RepoSpec,
    target_org: str,
    api_url: str,
    token: str | None,
    dry_run: bool,
) -> dict[str, Any]:
    """Migrate one repository and apply branch protection parity."""
    protection = build_branch_protection_payload(spec)
    result = {
        "repo": f"{target_org}/{spec.name}",
        "source_url": spec.source_url,
        "default_branch": spec.default_branch,
        "dry_run": dry_run,
        "branch_protection": protection,
    }
    if dry_run:
        LOG.info("[DRY-RUN] Would create & mirror %s -> %s (protection: %d approvals, CODEOWNERS=%s)",
                 spec.source_url, result["repo"], spec.required_approvals, spec.require_code_owners)
        return result

    if not token:
        raise RuntimeError("GITHUB_TOKEN is required when running without --dry-run.")

    created = _github_request(
        api_url,
        token,
        "POST",
        f"/orgs/{target_org}/repos",
        {"name": spec.name, "private": spec.visibility == "private", "auto_init": False},
    )
    mirror_repository(spec.source_url, created["clone_url"])
    _github_request(
        api_url,
        token,
        "PUT",
        f"/repos/{target_org}/{spec.name}/branches/{spec.default_branch}/protection",
        protection,
    )
    LOG.info("Migrated and protected %s", result["repo"])
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Automated Bitbucket -> GitHub Enterprise repo migration CLI.")
    parser.add_argument("--manifest", type=Path, required=True, help="Path to JSON manifest file.")
    parser.add_argument("--target-org", default="example-org", help="Target GitHub organization.")
    parser.add_argument("--api-url", default=os.getenv("GITHUB_API_URL", "https://api.github.com"))
    parser.add_argument("--dry-run", action="store_true", help="Validate and log actions without making changes.")
    args = parser.parse_args(argv)

    specs = load_manifest(args.manifest)
    token = os.getenv("GITHUB_TOKEN")
    summary = [migrate_repo(s, args.target_org, args.api_url, token, args.dry_run) for s in specs]
    LOG.info("Processed %d repositories (dry_run=%s).", len(summary), args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
