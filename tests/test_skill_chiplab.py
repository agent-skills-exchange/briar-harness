# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline package contract checks, not CLI or hosted-simulation qualification."""

import hashlib
import json
from pathlib import Path
import re
import unittest

from agent_skills_exchange.dependencies import validate_manifest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "integrations/chiplab"


class ChiplabSkillTests(unittest.TestCase):
    def setUp(self):
        self.manifest = validate_manifest(
            json.loads((PACKAGE / "dependencies.json").read_text()))
        self.skill = (PACKAGE / "SKILL.md").read_text()
        self.reference = (PACKAGE / "reference.md").read_text()

    def test_standard_entrypoint_and_independent_features(self):
        self.assertTrue(self.skill.startswith("---\nname: chiplab\n"))
        self.assertIn("license: GPL-3.0-or-later\n", self.skill)
        self.assertIn("agent-skills-exchange-dependencies: dependencies.json", self.skill)
        self.assertEqual(self.manifest["features"], ["guidance", "cli-run"])
        self.assertEqual(self.manifest["skills"], [])
        self.assertEqual(self.manifest["hosts"], [])
        for field in ["software", "network", "credentials", "lockfiles"]:
            self.assertTrue(all(item["applies_to"] == ["cli-run"]
                                for item in self.manifest[field]))
        self.assertTrue(all(item["support"]["status"] == "declared"
                            for item in self.manifest["platforms"]))

    def test_locked_source_and_dependency_references(self):
        record = self.manifest["lockfiles"][0]
        data = (PACKAGE / record["path"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
        lock = json.loads(data)
        self.assertRegex(lock["commit"], r"^[0-9a-f]{40}$")
        self.assertEqual(lock["version"], self.manifest["software"][0]["version"]["constraint"])
        self.assertIn("/download/" + lock["tag"] + "/", lock["archive"]["url"])
        self.assertRegex(lock["archive"]["sha256"], r"^[0-9a-f]{64}$")
        self.assertIn("Cargo.lock", [item["path"] for item in lock["source_files"]])
        for item in lock["source_files"]:
            self.assertIn("/" + lock["commit"] + "/", item["url"])
            self.assertRegex(item["sha256"], r"^[0-9a-f]{64}$")

    def test_all_package_local_references_are_recoverable(self):
        for name in ["SKILL.md", "README.md", "reference.md"]:
            for link in re.findall(r"\]\(([^)]+)\)", (PACKAGE / name).read_text()):
                if not link.startswith("https://"):
                    self.assertTrue((PACKAGE / link).is_file(), link)
        for item in self.manifest["software"]:
            self.assertTrue((PACKAGE / item["installation"]["instructions"]).is_file())
        self.assertTrue((PACKAGE / self.manifest["credentials"][0]["provisioning"]).is_file())
        self.assertIn("recursive-include integrations *.md *.json", (ROOT / "MANIFEST.in").read_text())

    def test_lifecycle_and_nonpassing_results_are_explicit(self):
        for boundary in ["no MCP registration", "does not prove a submitted remote job stopped",
                         "Do not run `codex mcp add`", "zero executed tests",
                         "Exit 3 means", "exit 4 means", "No Briar service",
                         "negative control", "scripted peripheral inputs/outputs"]:
            self.assertIn(boundary, self.skill)
        self.assertIn("CHIPLAB_URL=https://chiplab.veecle.ai", self.reference)
        self.assertIn("--json", self.reference)
        self.assertIn("MCP OAuth login is neither required", (PACKAGE / "README.md").read_text())
        self.assertNotIn("[mcp_servers.chiplab]", self.skill + self.reference)
        self.assertFalse(any(PACKAGE.rglob("*.py")))
        self.assertFalse(any(PACKAGE.rglob("*.sh")))


if __name__ == "__main__":
    unittest.main()
