#!/usr/bin/env python3
"""Validate or create safe Codex projections of canonical Cursor skills."""

from __future__ import annotations

import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FRONTMATTER_NAME_RE = re.compile(r'(?m)^name:\s*"?([a-z0-9-]+)"?\s*$')
IGNORED_PARTS = {"__pycache__", ".git"}


class ProjectionError(RuntimeError):
    pass


def relative_source_parts(value: str) -> list[str]:
    """Require an explicit, portable path without normalising away hazards."""
    if not isinstance(value, str) or not value:
        raise ProjectionError("source path must be a non-empty relative path")
    parts = value.split("/")
    if any(not NAME_RE.fullmatch(part) for part in parts):
        raise ProjectionError("source path components must be kebab-case (no absolute paths or traversal)")
    if {"archive", "archives"} & set(parts):
        raise ProjectionError("archived sources cannot be projected")
    return parts


def confined_source(root: Path, relative: str) -> Path:
    source = root
    for part in relative_source_parts(relative):
        source = source / part
        if source.is_symlink():
            raise ProjectionError(f"symlink in canonical source path is forbidden: {source}")
    if not source.resolve().is_relative_to(root.resolve()):
        raise ProjectionError("canonical source escapes its root")
    return source


def load_manifest(path: Path, *, legacy_managed_root: str | None = None) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ProjectionError("manifest must be an object")
    version = data.get("schema_version")
    if version not in {1, 2}:
        raise ProjectionError("unsupported manifest schema_version")
    items = data.get("skills", [])
    if not isinstance(items, list):
        raise ProjectionError("manifest skills must be a list")
    if any(not isinstance(item, dict) for item in items):
        raise ProjectionError("manifest skills must be objects")
    names = [item.get("name") for item in items]
    if not names or any(not isinstance(name, str) or not NAME_RE.fullmatch(name) for name in names):
        raise ProjectionError("manifest skill names must be unique kebab-case strings")
    if len(names) != len(set(names)):
        raise ProjectionError("manifest contains duplicate skill names")
    legacy_names = []
    for item in items:
        source_parts = relative_source_parts(item.get("source_path", item["name"]))
        if source_parts[-1] != item["name"]:
            raise ProjectionError("source_path leaf must match the skill name")
        allow_override = item.get("allow_managed_cursor_override", False)
        if not isinstance(allow_override, bool):
            raise ProjectionError("allow_managed_cursor_override must be boolean")
        frontmatter_name = item.get("frontmatter_name")
        if frontmatter_name is not None and (
            not isinstance(frontmatter_name, str) or not NAME_RE.fullmatch(frontmatter_name)
        ):
            raise ProjectionError("frontmatter_name must be a kebab-case string")
        pointers = item.get("allowed_runtime_pointers", [])
        if not isinstance(pointers, list) or any(not isinstance(entry, str) or not entry for entry in pointers):
            raise ProjectionError("allowed_runtime_pointers must be a list of relative paths")
        legacy = item.get("legacy_projection_names", [])
        if not isinstance(legacy, list) or any(
            not isinstance(entry, str) or not NAME_RE.fullmatch(entry) for entry in legacy
        ):
            raise ProjectionError("legacy_projection_names must be a list of kebab-case strings")
        legacy_names.extend(legacy)
    if len(legacy_names) != len(set(legacy_names)) or set(legacy_names) & set(names):
        raise ProjectionError("legacy projection names must be unique and differ from skill names")
    if version == 1:
        if "managed_cursor_root" not in data and legacy_managed_root is None:
            raise ProjectionError("legacy managed root must be explicitly supplied")
        data.setdefault("managed_cursor_root", legacy_managed_root)
    managed_root = data.get("managed_cursor_root")
    if not isinstance(managed_root, str) or not managed_root.strip():
        raise ProjectionError("managed_cursor_root must be a non-empty path string")
    return data


def tree_files(root: Path) -> list[Path]:
    files = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ProjectionError(f"symlink inside skill tree is forbidden: {path}")
        if not path.is_file() and not path.is_dir():
            raise ProjectionError(f"special file inside skill tree is forbidden: {path}")
        if any(part in IGNORED_PARTS for part in path.relative_to(root).parts):
            continue
        if path.is_file() and path.suffix != ".pyc":
            files.append(path)
    return files


def tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in tree_files(root):
        relative = path.relative_to(root).as_posix().encode()
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        content = path.read_bytes()
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()


def skill_name(skill_md: Path) -> str:
    text = skill_md.read_text(encoding="utf-8")
    match = FRONTMATTER_NAME_RE.search(text)
    if not match:
        raise ProjectionError(f"missing frontmatter name: {skill_md}")
    return match.group(1)


def validate_source(
    source: Path, expected_name: str, forbidden: list[str], frontmatter_name: str | None = None,
    allowed_pointers: list[str] | None = None,
) -> None:
    if source.is_symlink() or not source.is_dir():
        raise ProjectionError(f"canonical source must be a real directory: {source}")
    skill_md = source / "SKILL.md"
    if not skill_md.is_file():
        raise ProjectionError(f"missing SKILL.md: {source}")
    declared = skill_name(skill_md)
    declared_expected = frontmatter_name or expected_name
    if declared != declared_expected or source.name != expected_name:
        raise ProjectionError(
            f"name mismatch: directory={source.name} frontmatter={declared} expected={expected_name}"
        )
    violations = []
    pointers = set(allowed_pointers or [])
    for path in tree_files(source):
        relative = path.relative_to(source).as_posix()
        matched = any(fnmatch.fnmatch(path.name, pattern) or fnmatch.fnmatch(relative, pattern) for pattern in forbidden)
        if not matched:
            continue
        if relative in pointers:
            blob = path.read_bytes()
            if b"POINTER ONLY" not in blob or b"@" in blob or len(blob) > 4096:
                violations.append(f"{relative} (pointer exception refused)")
            continue
        violations.append(relative)
    if violations:
        raise ProjectionError(
            f"runtime state/secret-shaped files are forbidden in {expected_name}: {', '.join(violations)}"
        )


def projection_state(source: Path, destination: Path) -> tuple[str, str]:
    if destination.is_symlink():
        raw = Path(os.readlink(str(destination)))
        resolved = (destination.parent / raw).resolve() if not raw.is_absolute() else raw.resolve()
        if resolved != source.resolve():
            return "wrong-link", f"points to {resolved}"
        if destination.stat().st_ino != source.stat().st_ino:
            return "inode-mismatch", "link and source do not resolve to the same directory inode"
        if tree_digest(destination) != tree_digest(source):
            return "hash-mismatch", "link and source tree hashes differ"
        return "ok", tree_digest(source)
    if destination.exists():
        if destination.is_dir():
            same = tree_digest(destination) == tree_digest(source)
            return "real-directory", "content identical" if same else "content divergent"
        return "occupied", "destination is not a directory or symlink"
    return "missing", "projection does not exist"


def _reconcile_legacy_projection(
    canonical_root: Path, projection_root: Path, source: Path,
    legacy_name: str, *, apply: bool,
) -> None:
    destination = projection_root / legacy_name
    if not destination.exists() and not destination.is_symlink():
        return
    if not destination.is_symlink():
        raise ProjectionError(
            f"{legacy_name}: legacy projection is not a symlink; preserve/reconcile it manually"
        )
    raw_value = os.readlink(str(destination))
    raw = Path(raw_value)
    resolved = (destination.parent / raw).resolve() if not raw.is_absolute() else raw.resolve()
    allowed = {source.resolve()}
    previous_source = (canonical_root / legacy_name).resolve()
    if previous_source.is_relative_to(canonical_root.resolve()):
        allowed.add(previous_source)
    if resolved not in allowed:
        raise ProjectionError(f"{legacy_name}: legacy projection points to unrelated path {resolved}")
    if resolved == source.resolve():
        print(f"KEPT {legacy_name}: verified compatibility projection {destination}")
        return
    if not apply:
        raise ProjectionError(f"{legacy_name}: verified legacy projection needs a path update; rerun with --apply")
    # Preserve the installed name; replace only the verified symlink, atomically.
    # A failed replacement leaves the original projection intact.
    with tempfile.TemporaryDirectory(prefix=".briar-alias-", dir=projection_root) as temporary:
        replacement = Path(temporary) / "link"
        replacement.symlink_to(source, target_is_directory=True)
        if not destination.is_symlink() or os.readlink(destination) != raw_value:
            raise ProjectionError(f"{legacy_name}: projection changed during reconciliation")
        os.replace(replacement, destination)
    print(f"MIGRATED {legacy_name}: preserved compatibility projection {destination} -> {source}")


def run(manifest_path: Path, *, apply: bool, inspect_source=None,
        authorize_projection=None, legacy_managed_root=None) -> int:
    if type(apply) is not bool:
        raise ProjectionError("apply must be boolean")
    if apply and (not callable(inspect_source) or not callable(authorize_projection)):
        raise ProjectionError("activation requires explicit inspection and authorization")
    manifest = load_manifest(manifest_path, legacy_managed_root=legacy_managed_root)
    repo = manifest_path.parent.resolve()
    canonical_root = confined_source(repo, manifest["canonical_root"])
    projection_root = Path(manifest["projection_root"]).expanduser()
    managed_cursor_root = Path(manifest["managed_cursor_root"]).expanduser()
    if not managed_cursor_root.is_absolute():
        managed_cursor_root = repo / managed_cursor_root
    forbidden = manifest.get("forbidden_runtime_names", [])
    failures = []
    for item in manifest["skills"]:
        name = item["name"]
        destination = projection_root / name
        try:
            source = confined_source(canonical_root, item.get("source_path", name))
            managed_skill = managed_cursor_root / name
            if (managed_skill.exists() or managed_skill.is_symlink()) and not item.get("allow_managed_cursor_override", False):
                raise ProjectionError(
                    f"{name}: collides with Cursor-managed skill {managed_skill}; "
                    "set allow_managed_cursor_override=true only for an intentional override"
                )
            validate_source(
                source, name, forbidden, item.get("frontmatter_name"),
                item.get("allowed_runtime_pointers"),
            )
            digest = tree_digest(source)
            if inspect_source is not None:
                _verified_callback(inspect_source, source, digest)
            state, detail = projection_state(source, destination)
            if apply:
                legacy_preimages = {}
                for legacy_name in item.get("legacy_projection_names", []):
                    path = projection_root / legacy_name
                    legacy_preimages[str(path)] = os.readlink(path) if path.is_symlink() else None
                _verified_callback(authorize_projection, {
                    "source": str(source), "source_sha256": digest,
                    "destination": str(destination), "destination_state": state,
                    "legacy_preimages": legacy_preimages})
                if tree_digest(source) != digest:
                    raise ProjectionError("source changed during admission")
            if state == "missing" and apply:
                projection_root.mkdir(parents=True, exist_ok=True)
                destination.symlink_to(source, target_is_directory=True)
                state, detail = projection_state(source, destination)
            if state != "ok":
                raise ProjectionError(
                    f"{name}: projection {state} ({detail}); preserve/reconcile any real directory manually"
                )
            for legacy_name in item.get("legacy_projection_names", []):
                _reconcile_legacy_projection(
                    canonical_root, projection_root, source, legacy_name, apply=apply,
                )
            print(f"OK {name}: {destination} -> {source} sha256={detail[:12]}")
        except (OSError, ProjectionError) as exc:
            failures.append(str(exc))
            print(f"FAIL {exc}", file=sys.stderr)
    return 1 if failures else 0



def _verified_callback(callback, *args):
    """Required external verification protocol, not an authority implementation."""
    try:
        result = callback(*args)
    except Exception:
        raise ProjectionError("projection admission failed") from None
    if result is not None:
        raise ProjectionError("verification must raise on denial and return None on success")
