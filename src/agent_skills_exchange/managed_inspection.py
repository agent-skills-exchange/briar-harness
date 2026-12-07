# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional managed-host evidence binding, not a scanner or authority service."""

import hashlib
import os
from pathlib import Path
import re
import stat

from .dependencies import DependencyError
from .inspection import _canonical, _parse_report_bytes
from .packages import verify_cache

SCANNER_VERSION = "2.13.9"
POLICY_ID = "ase-managed-skillspector-static-v1"
POLICY = {"id": POLICY_ID, "scanner_version": SCANNER_VERSION, "maximum_score": 50,
          "llm": False, "baseline": False, "any_findings_require_review": True,
          "uncaveated_complete_required": True}


def _require(condition, code="invalid_managed_inspection"):
    if not condition:
        raise DependencyError(code)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _host_call(callback, *args):
    try:
        return callback(*args)
    except Exception:
        raise DependencyError("managed_inspection_verifier_failed") from None


def _read(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1)
        raw = stream.read()
        after = os.fstat(stream.fileno())
        _require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
                  before.st_ctime_ns) == (after.st_dev, after.st_ino, after.st_size,
                                         after.st_mtime_ns, after.st_ctime_ns))
        return raw


def _snapshot(lock, bundle, manifest):
    """Check every file, size, mode and directory; no ignored runtime files."""
    root = bundle / "source"
    _require(not root.is_symlink() and root.is_dir())
    actual = {"": ["directory", stat.S_IMODE(root.stat().st_mode)]}
    expected = {row["path"]: row for row in lock["files"]}
    seen = set()
    for directory, dirs, names in os.walk(root, followlinks=False):
        for name in dirs + names:
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            info = path.lstat()
            _require(not path.is_symlink())
            if stat.S_ISDIR(info.st_mode):
                actual[relative] = ["directory", stat.S_IMODE(info.st_mode)]
            else:
                _require(stat.S_ISREG(info.st_mode) and relative in expected)
                _require("__pycache__" not in path.relative_to(root).parts
                         and path.suffix not in {".pyc", ".pyo"})
                raw = _read(path)
                row = expected[relative]
                _require(len(raw) == row["size"] and _sha(raw) == row["sha256"],
                         "managed_inspection_source_mismatch")
                actual[relative] = ["file", stat.S_IMODE(info.st_mode), _sha(raw)]
                seen.add(relative)
    _require(seen == set(expected), "managed_inspection_source_mismatch")
    expected_dirs = {""} | {parent.as_posix() for name in expected
                            for parent in Path(name).parents if parent != Path(".")}
    _require({name for name, row in actual.items() if row[0] == "directory"} == expected_dirs,
             "managed_inspection_source_mismatch")
    _require(manifest["format"] == "skillspector-source-v1"
             and manifest["contents"] == actual, "managed_inspection_source_mismatch")


def verify_managed_inspection_evidence(lock, cache, bundle, *, expected,
                                       verify_custody, assess_report):
    """Verify current managed evidence using independently provisioned host gates.

    expected identities and both callbacks must come from trusted operator state,
    never the scanned package or bundle. A callback is not trusted merely because
    it is callable. No-op callbacks fail; fabricated accepting callbacks can lie.
    The host must enforce their provenance, runtime and filesystem custody.
    This function launches nothing, changes nothing and grants no authority.
    """
    try:
        _require(callable(verify_custody) and callable(assess_report),
                 "managed_inspection_verifier_required")
        _require(type(expected) is dict and set(expected) == {
            "decision_sha256", "scanner_pin_sha256", "scanner_executable_sha256",
            "integration_sha256", "limits", "source_origin"})
        for key in ("decision_sha256", "scanner_pin_sha256", "scanner_executable_sha256"):
            _require(type(expected[key]) is str and re.fullmatch("[0-9a-f]{64}", expected[key]))
        _require(type(expected["source_origin"]) is str
                 and Path(expected["source_origin"]).is_absolute())
        _require(type(expected["integration_sha256"]) is dict and expected["integration_sha256"])
        for key, value in expected["integration_sha256"].items():
            _require(type(key) is str and type(value) is str and re.fullmatch("[0-9a-f]{64}", value))
        _require(type(expected["limits"]) is dict and expected["limits"])
        _require(all(type(k) is str and type(v) is int and v > 0 for k, v in expected["limits"].items()))
        verified = verify_cache(lock, cache)
        bundle = Path(bundle)
        _require(bundle.is_absolute() and bundle.resolve() == bundle
                 and stat.S_IMODE(bundle.stat().st_mode) == 0o700
                 and bundle.stat().st_uid == os.getuid())
        names = ("decision.json", "run.json", "inspection.json", "report.json",
                 "source-manifest.json", "scanner-pin.json")
        buffers = {name: _read(bundle / name) for name in names}
        _require(_sha(buffers["decision.json"]) == expected["decision_sha256"],
                 "managed_inspection_decision_mismatch")
        values = {name: _parse_report_bytes(raw) for name, raw in buffers.items()}
        decision, run, worker, report, manifest, pin = (values[name] for name in names)
        _require(decision["format"] == "skillspector-decision-v1"
                 and decision["accepted"] is True
                 and decision["recommendation"] == "passed-static-checks"
                 and decision["not_installation_approval"] is True,
                 "managed_inspection_not_accepted")
        job = decision["job"]
        _require(type(job["returncode"]) is int and job["returncode"] == 0
                 and job["stopped"] is True and job["runtime_removed"] is True,
                 "managed_inspection_not_stopped")
        _require(decision["run_sha256"] == _sha(buffers["run.json"])
                 and worker["run_sha256"] == decision["run_sha256"]
                 and decision["inspection_sha256"] == _sha(buffers["inspection.json"])
                 and worker["report_sha256"] == _sha(buffers["report.json"])
                 and type(worker["report_bytes"]) is int
                 and worker["report_bytes"] == len(buffers["report.json"])
                 and worker["source_manifest_sha256"] == _sha(buffers["source-manifest.json"]))
        _require(run["format"] == "skillspector-custody-v1"
                 and run["source_origin"] == expected["source_origin"]
                 and type(run["maximum_score"]) is int and run["maximum_score"] == 50
                 and run["scanner_pin_sha256"] == expected["scanner_pin_sha256"]
                 and _sha(buffers["scanner-pin.json"]) == expected["scanner_pin_sha256"]
                 and run["scanner_executable_sha256"] == expected["scanner_executable_sha256"]
                 and run["integration_sha256"] == expected["integration_sha256"]
                 and run["limits"] == expected["limits"], "managed_inspection_binding_mismatch")
        _require(pin["version"] == SCANNER_VERSION
                 and report["metadata"]["skillspector_version"] == SCANNER_VERSION,
                 "inspection_version_mismatch")
        metadata = report["metadata"]
        _require(metadata["llm_requested"] is False and metadata["meta_analysis_applied"] is False
                 and metadata["inference_usage"] == [], "inspection_not_static")
        _require(type(report["suppressed_count"]) is int and report["suppressed_count"] == 0
                 and report["suppressed"] == [] and report["issues"] == [],
                 "inspection_findings_require_review")
        _require(report["skill"]["source"] == "/mnt", "managed_inspection_source_mismatch")
        components = report["components"]
        package_files = {row["path"]: row["size"] for row in lock["files"]}
        _require(type(components) is list and len(components) == len(package_files)
                 and all(type(row["size_bytes"]) is int for row in components)
                 and {row["path"]: row["size_bytes"] for row in components} == package_files,
                 "managed_inspection_source_mismatch")
        _require(type(worker["scanner_exit"]) is int and worker["scanner_exit"] == 0
                 and type(worker["returncode"]) is int and worker["returncode"] == 0
                 and worker["summary"] == job["stdout"]
                 and worker["presentation_requires_review"] is False)
        custody = _host_call(verify_custody, bundle)
        _require(type(custody) is dict and custody.get("integrity_verified") is True
                 and custody.get("accepted") is True
                 and custody.get("report_sha256") == worker["report_sha256"]
                 and custody.get("source_manifest_sha256") == worker["source_manifest_sha256"],
                 "managed_inspection_custody_failed")
        assessment = _host_call(assess_report, _parse_report_bytes(buffers["report.json"]),
                                50, worker["scanner_exit"])
        _require(type(assessment) is dict and assessment.get("passed") is True
                 and assessment.get("status") == "OK" and assessment == worker["verdict"],
                 "managed_inspection_report_failed")
        coverage = report["analysis_completeness"]
        _require(report["execution_successful"] is True and coverage["execution_successful"] is True
                 and coverage["is_complete"] is True and coverage["status"] == "complete"
                 and not any(coverage[key] for key in ("ledger_exceptions", "scope_exclusions", "limitations")),
                 "inspection_incomplete")
        _require(all(type(coverage[key]) is int and coverage[key] == len(package_files)
                     for key in ("total_components", "scanned_components", "fully_inspected_files"))
                 and coverage["partially_inspected_files"] == 0
                 and coverage["entirely_uninspected_files"] == 0, "inspection_incomplete")
        risk = report["risk_assessment"]
        _require(type(risk["score"]) is int and 0 <= risk["score"] <= 50
                 and risk["severity"] in {"LOW", "MEDIUM", "INFO", "NONE"},
                 "inspection_findings_require_review")
        _snapshot(lock, bundle, manifest)
        _require(all(_read(bundle / name) == raw for name, raw in buffers.items()),
                 "managed_inspection_changed")
        verify_cache(lock, cache)
        return {"valid": True, "inspection_passed": True, "policy_id": POLICY_ID,
                "policy_sha256": _sha(_canonical(POLICY)),
                "scanner_version": SCANNER_VERSION, "package_sha256": verified["package_sha256"],
                "decision_sha256": expected["decision_sha256"], "report_sha256": worker["report_sha256"],
                "scanner_pin_sha256": expected["scanner_pin_sha256"],
                "expected_identity_origin_verified": False, "scanner_runtime_verified": False,
                "receipt_is_authority": False, "approval_granted": False, "activated": False}
    except DependencyError:
        raise
    except Exception:
        # Host callbacks may fail with sensitive transport/configuration errors.
        raise DependencyError("invalid_managed_inspection") from None
