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
        self.assertEqual(self.manifest["features"], ["guidance", "cli-setup", "cli-run"])
        self.assertEqual(self.manifest["skills"], [])
        self.assertEqual(self.manifest["hosts"], [])
        for field in ["software", "network", "credentials", "lockfiles"]:
            self.assertTrue(all("guidance" not in item["applies_to"]
                                for item in self.manifest[field]))
        self.assertTrue(all(item["support"]["status"] == "declared"
                            for item in self.manifest["platforms"]))

    def test_locked_source_and_dependency_references(self):
        record = self.manifest["lockfiles"][0]
        data = (PACKAGE / record["path"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
        lock = json.loads(data)
        self.assertRegex(lock["commit"], r"^[0-9a-f]{40}$")
        client = next(item for item in self.manifest["software"] if item["id"] == "chiplab-cli")
        self.assertEqual(lock["version"], client["version"]["constraint"])
        self.assertIn("/download/" + lock["tag"] + "/", lock["archive"]["url"])
        self.assertRegex(lock["archive"]["sha256"], r"^[0-9a-f]{64}$")
        self.assertIn("Cargo.lock", [item["path"] for item in lock["source_files"]])
        for item in lock["source_files"]:
            self.assertIn("/" + lock["commit"] + "/", item["url"])
            self.assertRegex(item["sha256"], r"^[0-9a-f]{64}$")

    def test_all_package_local_references_are_recoverable(self):
        for name in ["SKILL.md", "README.md", "reference.md", "setup.md"]:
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

    def test_setup_uses_the_locked_download_and_no_global_mcp_installation(self):
        setup = (PACKAGE / "setup.md").read_text()
        lock = json.loads((PACKAGE / "upstream.lock.json").read_text())
        self.assertIn(lock["archive"]["url"], setup)
        self.assertIn(lock["archive"]["sha256"], setup)
        self.assertIn("cli-setup", self.manifest["lockfiles"][0]["applies_to"])
        self.assertLess(setup.index("sha256sum --check"), setup.index("tar --extract"))
        self.assertLess(setup.index("tar --extract"), setup.index("install -m 0755"))
        self.assertIn("--proto-redir '=https'", setup)
        self.assertIn("thumbv7em-none-eabihf", setup)
        self.assertIn("read -r -s", setup)
        self.assertIn("trap 'unset task_chiplab_token' EXIT", setup)
        self.assertNotIn("export CHIPLAB_TOKEN", setup)
        self.assertNotIn("[mcp_servers.chiplab]", setup)
        self.assertNotIn("/latest/", setup)

    def test_requested_installation_is_automated_but_does_not_authorize_service_use(self):
        self.assertIn("When the user asks for installation, carry out the approved setup steps", self.skill)
        self.assertIn("Missing service credentials do not block", self.skill)
        self.assertIn("simulation submission separate from installation", self.skill)
        self.assertIn("do not infer\npermission for account or credential operations", (PACKAGE / "setup.md").read_text())


if __name__ == "__main__":
    unittest.main()
