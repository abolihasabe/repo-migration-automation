import unittest
from pathlib import Path

from migrate_repos import build_branch_protection_payload, load_manifest, migrate_repo


class TestMigrateRepos(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest_path = Path(__file__).resolve().parent.parent / "repos.example.json"

    def test_load_manifest(self) -> None:
        specs = load_manifest(self.manifest_path)
        self.assertEqual(len(specs), 2)
        self.assertEqual(specs[0].name, "payments-gateway-service")
        self.assertTrue(specs[0].require_code_owners)

    def test_branch_protection_payload(self) -> None:
        spec = load_manifest(self.manifest_path)[0]
        payload = build_branch_protection_payload(spec)
        self.assertTrue(payload["enforce_admins"])
        self.assertTrue(payload["required_linear_history"])
        self.assertFalse(payload["allow_force_pushes"])
        self.assertEqual(payload["required_pull_request_reviews"]["required_approving_review_count"], 2)

    def test_dry_run_migration(self) -> None:
        spec = load_manifest(self.manifest_path)[0]
        res = migrate_repo(spec, "demo-org", "https://api.github.com", token=None, dry_run=True)
        self.assertTrue(res["dry_run"])
        self.assertEqual(res["repo"], "demo-org/payments-gateway-service")


if __name__ == "__main__":
    unittest.main()
