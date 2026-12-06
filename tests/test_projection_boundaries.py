"""Activation gates use temporary fixtures only; no installed skills touched."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from agent_skills_exchange import projection


class ProjectionBoundaries(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'skills/example-skill'
        self.source.mkdir(parents=True)
        self.body = self.source / 'SKILL.md'
        self.body.write_text('---\nname: example-skill\n---\nExample\n')
        self.destination = self.root / 'projections/example-skill'
        self.manifest = self.root / 'manifest.json'
        self.manifest.write_text(json.dumps(dict(schema_version=2, canonical_root='skills',
            projection_root=str(self.destination.parent), managed_cursor_root=str(self.root / 'managed'),
            forbidden_runtime_names=['.env'], skills=[dict(name='example-skill')])) )

    def run_projection(self, inspector, authorizer):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            result = projection.run(self.manifest, apply=True, inspect_source=inspector,
                                    authorize_projection=authorizer)
        return result, stream.getvalue()

    def test_apply_requires_both_callbacks_before_mutation(self):
        for inspector, authorizer in ((None, None), (lambda *args: None, None),
                                       (None, lambda *args: None)):
            with self.assertRaises(projection.ProjectionError):
                self.run_projection(inspector, authorizer)
            self.assertFalse(self.destination.parent.exists())

    def test_inspection_denial_prevents_authorization_and_projection(self):
        for value in (False, True, 'accepted', {}):
            called = []
            result, _ = self.run_projection(lambda *args: value, lambda binding: called.append(binding))
            self.assertEqual(result, 1)
            self.assertEqual(called, [])
            self.assertFalse(self.destination.parent.exists())

    def test_authorization_denial_preserves_paths(self):
        for value in (False, True, 'approved', {}):
            result, _ = self.run_projection(lambda *args: None, lambda binding: value)
            self.assertEqual(result, 1)
            self.assertFalse(self.destination.parent.exists())

    def test_inspection_authorization_precede_activation(self):
        calls = []
        def inspect(source, digest):
            self.assertEqual(source, self.source)
            self.assertEqual(digest, projection.tree_digest(self.source))
            self.assertFalse(self.destination.parent.exists())
            calls.append('inspection')
        def authorize(binding):
            self.assertEqual(calls, ['inspection'])
            self.assertFalse(self.destination.parent.exists())
            self.assertEqual(binding['source'], str(self.source))
            self.assertEqual(binding['destination'], str(self.destination))
            self.assertEqual(binding['source_sha256'], projection.tree_digest(self.source))
            self.assertEqual(binding['destination_state'], 'missing')
            calls.append('authorization')
        self.assertEqual(self.run_projection(inspect, authorize)[0], 0)
        self.assertEqual(calls, ['inspection', 'authorization'])
        self.assertEqual(self.destination.resolve(), self.source)

    def test_changed_source_during_admission_blocks_activation(self):
        def mutate(binding):
            self.body.write_text('---\nname: example-skill\n---\nChanged\n')
        result, text = self.run_projection(lambda *args: None, mutate)
        self.assertEqual(result, 1)
        self.assertIn('source changed during admission', text)
        self.assertFalse(self.destination.parent.exists())

    def test_callback_exception_text_is_not_disclosed(self):
        def deny(*args):
            raise RuntimeError('synthetic-secret-response-body')
        result, text = self.run_projection(deny, lambda *args: None)
        self.assertEqual(result, 1)
        self.assertNotIn('synthetic-secret', text)
        self.assertFalse(self.destination.parent.exists())

    def test_readonly_check_never_needs_or_runs_authorization(self):
        def forbidden(*args):
            raise AssertionError('read-only check cannot authorize')
        with contextlib.redirect_stderr(io.StringIO()):
            result = projection.run(self.manifest, apply=False, authorize_projection=forbidden)
        self.assertEqual(result, 1)
        self.assertFalse(self.destination.parent.exists())

    def test_legacy_defaults_and_malformed_shapes_fail_closed(self):
        for data in ([], {'schema_version': 2, 'skills': None},
                     dict(schema_version=1, skills=[dict(name='example-skill')])):
            self.manifest.write_text(json.dumps(data))
            with self.assertRaises(projection.ProjectionError):
                projection.load_manifest(self.manifest)

    def test_import_has_no_home_or_scanner_startup(self):
        source = Path(projection.__file__).read_text()
        self.assertNotIn('subprocess', source)
        self.assertNotIn('Path.home()', source)
        self.assertNotIn('~/', source)
