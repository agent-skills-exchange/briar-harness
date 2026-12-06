"""Original synthetic projector regressions with test-only admission callbacks."""
from __future__ import annotations
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from types import SimpleNamespace
from agent_skills_exchange import projection

def fixture_run(path, *, apply, skillspector):
    assert skillspector is False
    return projection.run(path, apply=apply, inspect_source=lambda source, digest: None,
                          authorize_projection=lambda binding: None,
                          legacy_managed_root=str(path.parent / 'skills-cursor'))

def fixture_load(path):
    return projection.load_manifest(path, legacy_managed_root=str(path.parent / 'skills-cursor'))

MODULE = SimpleNamespace(run=fixture_run, load_manifest=fixture_load, os=projection.os,
    tree_digest=projection.tree_digest, ProjectionError=projection.ProjectionError,
    reconcile_legacy_projection=projection._reconcile_legacy_projection)

class ProjectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "skills/example-skill"
        self.dest_root = self.root / "agents"
        self.managed_root = self.root / "skills-cursor"
        self.source.mkdir(parents=True)
        (self.source / "SKILL.md").write_text(
            "---\nname: example-skill\ndescription: test\n---\n# Test\n",
            encoding="utf-8",
        )
        self.manifest = self.root / "shared-skills.json"
        self.write_manifest()

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self, *, allow_managed_override=False):
        self.manifest.write_text(json.dumps({
            "schema_version": 2,
            "canonical_root": "skills",
            "projection_root": str(self.dest_root),
            "managed_cursor_root": str(self.managed_root),
            "forbidden_runtime_names": [".env", "*.pem"],
            "skills": [{
                "name": "example-skill",
                "allow_managed_cursor_override": allow_managed_override,
            }],
        }), encoding="utf-8")

    def test_apply_creates_link_and_check_passes(self):
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)
        destination = self.dest_root / "example-skill"
        self.assertTrue(destination.is_symlink())
        self.assertEqual(MODULE.run(self.manifest, apply=False, skillspector=False), 0)
        self.assertEqual(destination.stat().st_ino, self.source.stat().st_ino)

    def test_missing_link_fails_check(self):
        self.assertEqual(MODULE.run(self.manifest, apply=False, skillspector=False), 1)

    def set_source_path(self, value):
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["skills"][0]["source_path"] = value
        self.manifest.write_text(json.dumps(data), encoding="utf-8")

    def group_source(self):
        section = self.root / "skills/workflow"
        section.mkdir()
        grouped = section / self.source.name
        self.source.rename(grouped)
        self.source = grouped
        self.set_source_path("workflow/example-skill")

    def test_grouped_source_keeps_flat_projection(self):
        self.group_source()
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)
        destination = self.dest_root / "example-skill"
        self.assertEqual(destination.resolve(), self.source)
        self.assertFalse((self.dest_root / "workflow").exists())
        self.assertEqual(MODULE.run(self.manifest, apply=False, skillspector=False), 0)
        self.assertEqual(destination.stat().st_ino, self.source.stat().st_ino)
        self.assertEqual(MODULE.tree_digest(destination), MODULE.tree_digest(self.source))

    def test_invalid_source_paths_fail_before_projection(self):
        for value in ("/example-skill", "../example-skill", "workflow/../example-skill",
                      "workflow/./example-skill", "workflow//example-skill",
                      "workflow/example-skill/", "workflow\\example-skill", "", None,
                      "workflow/other-skill", "archive/example-skill",
                      "archives/example-skill", "workflow/archive/example-skill"):
            with self.subTest(value=value):
                self.set_source_path(value)
                with self.assertRaises(MODULE.ProjectionError):
                    MODULE.run(self.manifest, apply=True, skillspector=False)
                self.assertFalse(self.dest_root.exists())

    def test_grouped_symlink_parent_is_rejected_inside_or_outside_root(self):
        for target in (self.root / "skills", self.root):
            with self.subTest(target=target):
                link = self.root / "skills/workflow"
                link.symlink_to(target, target_is_directory=True)
                self.set_source_path("workflow/example-skill")
                self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
                self.assertFalse(self.dest_root.exists())
                link.unlink()

    def test_symlink_canonical_root_is_rejected(self):
        (self.root / "linked-skills").symlink_to(self.root / "skills", target_is_directory=True)
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["canonical_root"] = "linked-skills"
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(MODULE.ProjectionError):
            MODULE.run(self.manifest, apply=True, skillspector=False)
        self.assertFalse(self.dest_root.exists())

    def test_grouped_source_preserves_occupied_destination(self):
        self.group_source()
        destination = self.dest_root / "example-skill"
        destination.mkdir(parents=True)
        (destination / "keep").write_text("owned elsewhere", encoding="utf-8")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertEqual((destination / "keep").read_text(), "owned elsewhere")

    def test_grouped_source_leaf_symlink_is_rejected(self):
        section = self.root / "skills/workflow"
        section.mkdir()
        (section / "example-skill").symlink_to(self.source, target_is_directory=True)
        self.set_source_path("workflow/example-skill")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse(self.dest_root.exists())

    def test_grouped_source_keeps_runtime_state_gate(self):
        self.group_source()
        (self.source / ".env").write_text("synthetic fixture", encoding="utf-8")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse(self.dest_root.exists())

    def test_grouped_source_keeps_managed_collision_gate(self):
        self.group_source()
        (self.managed_root / "example-skill").mkdir(parents=True)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse(self.dest_root.exists())

    def test_grouped_source_supports_verified_legacy_alias(self):
        self.group_source()
        self.add_legacy_projection()
        self.dest_root.mkdir()
        legacy = self.dest_root / "old-example-skill"
        legacy.symlink_to(self.source, target_is_directory=True)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)
        self.assertTrue(legacy.is_symlink())
        self.assertEqual(legacy.resolve(), self.source)
        self.assertEqual((self.dest_root / "example-skill").resolve(), self.source)
        self.assertEqual(MODULE.run(self.manifest, apply=False, skillspector=False), 0)

    def test_duplicate_grouped_names_are_rejected(self):
        self.group_source()
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["skills"].append({"name": "example-skill", "source_path": "engineering/example-skill"})
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(MODULE.ProjectionError):
            MODULE.run(self.manifest, apply=True, skillspector=False)
        self.assertFalse(self.dest_root.exists())

    def test_grouped_source_round_trip_restores_flat_layout(self):
        original = MODULE.tree_digest(self.source)
        self.group_source()
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)
        destination = self.dest_root / "example-skill"
        destination.unlink()
        self.source.rename(self.root / "skills/example-skill")
        self.source = self.root / "skills/example-skill"
        self.write_manifest()
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)
        self.assertEqual(MODULE.tree_digest(destination), original)

    def test_divergent_real_directory_is_never_replaced(self):
        destination = self.dest_root / "example-skill"
        destination.mkdir(parents=True)
        (destination / "SKILL.md").write_text("different", encoding="utf-8")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse(destination.is_symlink())
        self.assertEqual((destination / "SKILL.md").read_text(), "different")

    def test_wrong_link_fails(self):
        other = self.root / "other"
        other.mkdir()
        self.dest_root.mkdir()
        (self.dest_root / "example-skill").symlink_to(other, target_is_directory=True)
        self.assertEqual(MODULE.run(self.manifest, apply=False, skillspector=False), 1)

    def add_legacy_projection(self):
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["skills"][0]["legacy_projection_names"] = ["old-example-skill"]
        self.manifest.write_text(json.dumps(data), encoding="utf-8")

    def test_apply_migrates_verified_legacy_projection(self):
        self.add_legacy_projection()
        self.dest_root.mkdir()
        legacy = self.dest_root / "old-example-skill"
        legacy.symlink_to(self.root / "skills/old-example-skill")
        self.assertEqual(MODULE.run(self.manifest, apply=False, skillspector=False), 1)
        self.assertTrue(legacy.is_symlink())
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)
        self.assertTrue(legacy.is_symlink())
        self.assertEqual(legacy.resolve(), self.source)
        self.assertEqual(MODULE.run(self.manifest, apply=False, skillspector=False), 0)

    def test_legacy_alias_is_not_created_when_absent(self):
        self.add_legacy_projection()
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)
        self.assertFalse((self.dest_root / "old-example-skill").is_symlink())

    def test_failed_alias_replacement_preserves_original_link(self):
        self.add_legacy_projection()
        self.dest_root.mkdir()
        legacy = self.dest_root / "old-example-skill"
        previous = self.root / "skills/old-example-skill"
        legacy.symlink_to(previous)
        with mock.patch.object(MODULE.os, "replace", side_effect=OSError("synthetic replacement failure")):
            self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertTrue(legacy.is_symlink())
        self.assertEqual(legacy.readlink(), previous)
        self.assertFalse(list(self.dest_root.glob(".briar-alias-*")))

    def test_legacy_source_symlink_escape_is_rejected(self):
        self.add_legacy_projection()
        outside = self.root / "outside-source"
        outside.mkdir()
        (self.root / "skills/old-example-skill").symlink_to(outside, target_is_directory=True)
        self.dest_root.mkdir()
        legacy = self.dest_root / "old-example-skill"
        legacy.symlink_to(outside)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertEqual(legacy.resolve(), outside)

    def test_relative_legacy_alias_is_preserved_and_updated(self):
        self.add_legacy_projection()
        self.dest_root.mkdir()
        legacy = self.dest_root / "old-example-skill"
        legacy.symlink_to("./../skills/old-example-skill")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)
        self.assertEqual(legacy.resolve(), self.source)

    def test_changed_alias_preimage_is_not_overwritten(self):
        self.dest_root.mkdir()
        legacy = self.dest_root / "old-example-skill"
        previous = self.root / "skills/old-example-skill"
        legacy.symlink_to(previous)
        with mock.patch.object(MODULE.os, "readlink", side_effect=[str(previous), "changed-target"]):
            with self.assertRaisesRegex(MODULE.ProjectionError, "changed during reconciliation"):
                MODULE.reconcile_legacy_projection(self.root / "skills", self.dest_root,
                                                   self.source, "old-example-skill", apply=True)
        self.assertEqual(legacy.readlink(), previous)

    def test_apply_preserves_unverified_legacy_paths(self):
        self.add_legacy_projection()
        legacy = self.dest_root / "old-example-skill"
        legacy.mkdir(parents=True)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertTrue(legacy.is_dir())
        legacy.rmdir()
        unrelated = self.root / "unrelated"
        unrelated.mkdir()
        legacy.symlink_to(unrelated)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertTrue(legacy.is_symlink())

    def test_frontmatter_name_mismatch_fails(self):
        (self.source / "SKILL.md").write_text("---\nname: wrong\n---\n", encoding="utf-8")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)

    def test_runtime_state_filename_fails(self):
        (self.source / ".env").write_text("TOKEN=not-a-real-secret", encoding="utf-8")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)

    def test_nested_symlink_to_external_file_is_rejected(self):
        outside = self.root / "outside.txt"
        outside.write_text("private content", encoding="utf-8")
        (self.source / "reference.txt").symlink_to(outside)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse((self.dest_root / "example-skill").exists())

    def test_nested_directory_symlink_is_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.source / "reference").symlink_to(outside, target_is_directory=True)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse((self.dest_root / "example-skill").exists())

    def test_real_destination_with_symlink_is_rejected(self):
        self.dest_root.mkdir()
        destination = self.dest_root / "example-skill"
        destination.mkdir()
        (destination / "SKILL.md").symlink_to(self.source / "SKILL.md")
        self.assertEqual(MODULE.run(self.manifest, apply=False, skillspector=False), 1)

    def test_managed_cursor_collision_fails(self):
        managed = self.managed_root / "example-skill"
        managed.mkdir(parents=True)
        (managed / "SKILL.md").write_text("# Managed\n", encoding="utf-8")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse((self.dest_root / "example-skill").exists())

    def test_partial_managed_cursor_directory_fails(self):
        (self.managed_root / "example-skill").mkdir(parents=True)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse((self.dest_root / "example-skill").exists())

    def test_broken_managed_cursor_symlink_fails(self):
        self.managed_root.mkdir()
        (self.managed_root / "example-skill").symlink_to(self.root / "missing")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
        self.assertFalse((self.dest_root / "example-skill").exists())

    def test_explicit_managed_cursor_override_passes(self):
        managed = self.managed_root / "example-skill"
        managed.mkdir(parents=True)
        (managed / "SKILL.md").write_text("# Managed\n", encoding="utf-8")
        self.write_manifest(allow_managed_override=True)
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)

    def test_empty_managed_root_fails_closed(self):
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["managed_cursor_root"] = "  "
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(MODULE.ProjectionError, "non-empty"):
            MODULE.load_manifest(self.manifest)

    def test_v1_manifest_defaults_managed_root(self):
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["schema_version"] = 1
        data.pop("managed_cursor_root")
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(MODULE.load_manifest(self.manifest)["managed_cursor_root"], str(self.managed_root))

    def test_quoted_frontmatter_name_matches_directory(self):
        (self.source / "SKILL.md").write_text(
            '---\nname: "example-skill"\ndescription: test\n---\n# Test\n',
            encoding="utf-8",
        )
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)

    def test_signed_frontmatter_alias_passes(self):
        (self.source / "SKILL.md").write_text(
            "---\nname: briar\ndescription: test\n---\n# Test\n",
            encoding="utf-8",
        )
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["skills"][0]["frontmatter_name"] = "briar"
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 0)

    def test_runtime_pointer_exception_rejects_live_content(self):
        (self.source / "wake-allowlist.json").write_text(
            '{"description":"POINTER ONLY","admin":["x@y"]}',
            encoding="utf-8",
        )
        data = json.loads(self.manifest.read_text(encoding="utf-8"))
        data["forbidden_runtime_names"].append("wake-allowlist.json")
        data["skills"][0]["allowed_runtime_pointers"] = ["wake-allowlist.json"]
        self.manifest.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(MODULE.run(self.manifest, apply=True, skillspector=False), 1)
