"""Offline discovery regressions; no services, models, credentials or network."""
import json
import contextlib
import io
from pathlib import Path
import tempfile
import tomllib
import unittest

from agent_skills_exchange import discovery


class SkillDiscovery(unittest.TestCase):
    def test_unlisted_package_alias_is_not_promoted_to_core(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            owner = home/'catalogue/packages/example/skills/unlisted/SKILL.md'
            owner.parent.mkdir(parents=True)
            owner.write_text('---\nname: unlisted\ndescription: Fixture\n---\n')
            (home/'catalogue/unlisted').symlink_to(owner.parent, target_is_directory=True)
            policy = {'skill_roots': ['catalogue'], 'required_skill_names': [], 'optional_skill_names': []}
            for full in (False, True):
                self.assertFalse(discovery.discovery_states(home, policy, full)[str(owner)])

    def test_explicit_layout_without_hidden_laptop_roots(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            owner = home/'public/team/skills/fixture/SKILL.md'
            loader = home/'private/fixture/SKILL.md'
            for path in (owner, loader):
                path.parent.mkdir(parents=True)
                path.write_text('---\nname: fixture\ndescription: Fixture\n---\n')
            policy = {'skill_roots': [], 'host_loader_pairs': [{'loader_root': 'private', 'package_root': 'public/team/skills'}]}
            self.assertEqual(discovery.entrypoints(home, policy), {'fixture': [loader]})
            self.assertEqual(discovery.entrypoints(home, {'skill_roots': []}), {})

    def test_layout_traversal_and_invalid_shapes_rejected(self):
        for policy in ({'skill_roots': ['/outside']}, {'codex_homes': ['../outside']},
                       {'optional_plugin_skill_globs': ['../outside/*']},
                       {'host_loader_pairs': [{'loader_root': 'private'}]},
                       {'optional_skill_names': ['same', 'same']}, {'skill_roots': 'not-list'}):
            with self.subTest(policy=policy):
                with self.assertRaises(ValueError):
                    discovery.validate_layout(policy)

    def test_cyclic_category_alias_is_finite(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home/'catalogue/category').mkdir(parents=True)
            (home/'catalogue/category/loop').symlink_to(home/'catalogue', target_is_directory=True)
            policy = {'skill_roots': ['catalogue'], 'required_skill_names': [], 'optional_skill_names': []}
            self.assertEqual(discovery.discovery_states(home, policy), {})

    def test_lookup_cli_is_bounded_and_does_not_expose_body(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            for index in range(12):
                skill = home/'catalogue'/str(index)/'SKILL.md'
                skill.parent.mkdir(parents=True)
                skill.write_text('---\nname: fixture\ndescription: Fixture '+('x'*2000)+'\n---\nPRIVATE BODY NOT RETURNED\n')
            layout = home/'layout.json'
            layout.write_text(json.dumps({'skill_roots': ['catalogue'], 'optional_skill_names': []}))
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = discovery.main(['--base', str(home), '--layout', str(layout), '--query', 'fixture'])
            data = json.loads(stdout.getvalue())
            self.assertEqual(code, 0)
            self.assertLessEqual(len(stdout.getvalue().encode()), 4001)
            self.assertEqual(data['matches'], 12)
            self.assertEqual(data['returned'], len(data['skills']))
            self.assertNotIn('PRIVATE BODY', stdout.getvalue())

    def test_cli_requires_explicit_layout_or_cache_and_has_no_apply_route(self):
        for args in (['--base', '/fixture', '--name', 'example'],
                     ['--base', '/fixture', '--name', 'plugin:skill']):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(discovery.main(args), 2)
            self.assertEqual(json.loads(out.getvalue())['error'], 'discovery_inputs_invalid')
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            discovery.main(['--base', '/fixture', '--apply'])
        self.assertEqual(exc.exception.code, 2)

    def test_check_cli_reports_drift_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home/'editor').mkdir()
            originals = {}
            for filename in ('config.toml', 'lean.config.toml', 'full.config.toml'):
                path = home/'editor'/filename
                path.write_text('model="keep"\n')
                originals[path] = path.read_bytes()
            skill = home/'catalogue/core/SKILL.md'
            skill.parent.mkdir(parents=True)
            skill.write_text('---\nname: core\ndescription: Fixture\n---\n')
            layout = home/'layout.json'
            layout.write_text(json.dumps({'skill_roots': ['catalogue'], 'required_skill_names': ['core'], 'optional_skill_names': [], 'codex_homes': ['editor']}))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = discovery.main(['--base', str(home), '--layout', str(layout), '--check'])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out.getvalue())['drift_files'], 3)
            self.assertEqual({p: p.read_bytes() for p in originals}, originals)

    def test_optional_plugin_states_match_generator_policy_without_cache_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            paths = [home / h / 'plugins/cache/vendor/pages/1/skills/write-page/SKILL.md'
                     for h in ['.codex', '.codex-gm']]
            for path in paths:
                path.parent.mkdir(parents=True)
                path.write_text('Vendor instructions stay unchanged.')
            policy = {'skill_roots': [], 'required_skill_names': [],
                      'optional_skill_names': [], 'optional_plugin_skill_globs':
                      ['.codex*/plugins/cache/vendor/pages/*/skills/*/SKILL.md']}
            for full in [False, True]:
                states = discovery.discovery_states(home, policy, full)
                self.assertEqual(states, {str(p): full for p in paths})
                for path in paths:
                    self.assertEqual(path.read_text(), 'Vendor instructions stay unchanged.')

    def test_empty_states_preserve_profiles_without_injecting_skill_tables(self):
        for before in ['', 'model="fixture"\n',
                       '[skills]\nmax_context_tokens=1000\n',
                       '[[skills.config]]\npath="/fixture"\nenabled=false\n']:
            with self.subTest(before=before):
                self.assertEqual(discovery.repair_text(before, {}), before)

    def test_empty_states_still_reject_duplicate_config_paths(self):
        before = ('[[skills.config]]\npath="/fixture"\nenabled=false\n' * 2)
        with self.assertRaisesRegex(ValueError, 'duplicate configuration path'):
            discovery.repair_text(before, {})

    def test_private_host_loader_precedes_public_alias_without_optional_promotion(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            for name in ['working-patterns', 'toyota-way-practices']:
                public = home / '.cursor/skills/packages/agent-working-practices/skills' / name / 'SKILL.md'
                private = home / '.cursor/skills/operations' / name / 'SKILL.md'
                for path in [public, private]:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text('---\nname: '+name+'\ndescription: Fixture\n---\n')
                alias = home / '.agents/skills' / name
                alias.parent.mkdir(parents=True, exist_ok=True)
                alias.symlink_to(public.parent, target_is_directory=True)
            policy = {'skill_roots': ['.agents/skills', '.cursor/skills'],
                      'required_skill_names': ['working-patterns'],
                      'optional_skill_names': ['toyota-way-practices'], 'host_loader_pairs': [{'loader_root': '.cursor/skills/operations', 'package_root': '.cursor/skills/packages/agent-working-practices/skills'}]}
            for full in [False, True]:
                states = discovery.discovery_states(home, policy, full)
                for name, enabled in [('working-patterns', True), ('toyota-way-practices', full)]:
                    private = home / '.cursor/skills/operations' / name / 'SKILL.md'
                    public = home / '.cursor/skills/packages/agent-working-practices/skills' / name / 'SKILL.md'
                    self.assertEqual(states[str(private)], enabled)
                    self.assertFalse(states[str(public)])
                    self.assertEqual(discovery.entrypoints(home, policy)[name][0], private)

    def test_private_loader_requires_its_public_dependency(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            path = home / '.cursor/skills/operations/working-patterns/SKILL.md'
            path.parent.mkdir(parents=True)
            path.write_text('fixture')
            self.assertNotIn('working-patterns', discovery.entrypoints(home, {'skill_roots': [], 'host_loader_pairs': [{'loader_root': '.cursor/skills/operations', 'package_root': '.cursor/skills/packages/agent-working-practices/skills'}]}))

    def test_namespaced_plugin_uses_existing_body_not_stale_version(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            path = home / '.codex/plugins/cache/vendor/pages/0.1.42/skills/write-page/SKILL.md'
            path.parent.mkdir(parents=True)
            path.write_text('---\nname: write-page\n---\n')
            rows = discovery.plugin_metadata(home / '.codex/plugins/cache', 'pages:write-page')
            self.assertEqual([row['path'] for row in rows], [str(path)])
            self.assertIn('unproven', rows[0]['mode'])
            self.assertEqual(discovery.plugin_metadata(home / '.codex/plugins/cache', 'pages:missing'), [])

    def test_namespaced_plugin_ambiguity_and_traversal_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            for version in ['old', 'new']:
                path = home / f'.codex/plugins/cache/vendor/pages/{version}/skills/write-page/SKILL.md'
                path.parent.mkdir(parents=True)
                path.write_text('fixture')
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                discovery.plugin_metadata(home / '.codex/plugins/cache', 'pages:write-page')
            with self.assertRaisesRegex(ValueError, 'invalid'):
                discovery.plugin_metadata(home / '.codex/plugins/cache', 'pages:../../outside')

    def test_exact_catalogue_marketplace_disambiguates_providers(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            for provider in ['bundled', 'curated']:
                path = home / f'.codex/plugins/cache/{provider}/visualize/one/skills/visualize/SKILL.md'
                path.parent.mkdir(parents=True)
                path.write_text('fixture')
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                discovery.plugin_metadata(home / '.codex/plugins/cache', 'visualize:visualize')
            rows = discovery.plugin_metadata(home / '.codex/plugins/cache', 'visualize:visualize', 'curated')
            self.assertIn('/curated/', rows[0]['path'])
            with self.assertRaisesRegex(ValueError, 'invalid'):
                discovery.plugin_metadata(home / '.codex/plugins/cache', 'visualize:visualize', '../outside')

    def test_only_discovery_fields_change_and_repair_is_idempotent(self):
        before = 'model="unchanged"\n[features]\nshell_tool=true\n[skills]\nmax_context_tokens=1000\n[[skills.config]]\npath="/alias/SKILL.md"\nenabled=false # retain comment\nextra="retain"\n[plugins.fixture]\nenabled=false\n'
        states = {'/alias/SKILL.md': True, '/package/tests/SKILL.md': False}
        after = discovery.repair_text(before, states)
        data = tomllib.loads(after)
        self.assertEqual(data['model'], 'unchanged')
        self.assertEqual(data['features'], {'shell_tool': True})
        self.assertEqual(data['plugins'], {'fixture': {'enabled': False}})
        self.assertEqual(data['skills']['max_context_tokens'], 1000)
        self.assertEqual(data['skills']['config'][0]['extra'], 'retain')
        self.assertIn('# retain comment', after)
        self.assertEqual(discovery.repair_text(after, states), after)

    def test_absent_skills_table_and_missing_enabled_field(self):
        for before in ['model="fixture"\n', '[[skills.config]]\npath="/x"\n']:
            after = tomllib.loads(discovery.repair_text(before, {'/x': True}))
            self.assertTrue(after['skills']['config'][0]['enabled'])

    def test_duplicate_path_fails_closed(self):
        before = '[[skills.config]]\npath="/x"\nenabled=false\n[[skills.config]]\npath="/x"\nenabled=true\n'
        with self.assertRaises(ValueError):
            discovery.repair_text(before, {'/x': True})

    def test_one_alias_package_and_fixture_suppression_and_full_optional(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            for name in ['working-patterns', 'domain']:
                for root in ['.agents/skills', '.cursor/skills']:
                    path = home / root / name / 'SKILL.md'
                    path.parent.mkdir(parents=True)
                    path.write_text('---\nname: '+name+'\ndescription: Domain fixture\n---\n')
            fixture = home / '.agents/skills/packages/example/tests/fixture/SKILL.md'
            fixture.parent.mkdir(parents=True)
            fixture.write_text('---\nname: synthetic-example\ndescription: Do not discover\n---\n')
            policy = {'skill_roots': ['.agents/skills', '.cursor/skills'], 'required_skill_names': ['working-patterns'], 'optional_skill_names': ['domain']}
            for full in [False, True]:
                states = discovery.discovery_states(home, policy, full)
                self.assertTrue(states[str(home / '.agents/skills/working-patterns/SKILL.md')])
                self.assertFalse(states[str(home / '.cursor/skills/working-patterns/SKILL.md')])
                self.assertEqual(states[str(home / '.agents/skills/domain/SKILL.md')], full)
                self.assertFalse(states[str(fixture)])
            self.assertNotIn('synthetic-example', [x['name'] for x in discovery.metadata(home, policy)])

    def test_missing_or_demoted_required_guidance_fails(self):
        policy = {'skill_roots': [], 'required_skill_names': ['authority'], 'optional_skill_names': []}
        with self.assertRaises(ValueError):
            discovery.discovery_states(Path('/nonexistent'), policy)
        policy['optional_skill_names'] = ['authority']
        with self.assertRaisesRegex(ValueError, 'overlap'):
            discovery.discovery_states(Path('/nonexistent'), policy)

    def test_equal_owner_aliases_agree_but_copied_package_is_suppressed(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            owner = home / '.cursor/skills/packages/example/skills/core/SKILL.md'
            copy = home / '.agents/skills/packages/example/skills/core/SKILL.md'
            for path in [owner, copy]:
                path.parent.mkdir(parents=True)
                path.write_text('---\nname: core\ndescription: Fixture\n---\n')
            for root in ['.agents/skills', '.cursor/skills']:
                (home / root / 'core').symlink_to(owner.parent, target_is_directory=True)
            policy = {'skill_roots': ['.agents/skills', '.cursor/skills'], 'required_skill_names': ['core'], 'optional_skill_names': []}
            states = discovery.discovery_states(home, policy)
            self.assertTrue(states[str(owner)])
            self.assertTrue(states[str(home / '.agents/skills/core/SKILL.md')])
            self.assertTrue(states[str(home / '.cursor/skills/core/SKILL.md')])
            self.assertFalse(states[str(copy)])

    def test_both_homes_all_profiles_and_plan_idempotence(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            skill = home / '.agents/skills/core/SKILL.md'
            skill.parent.mkdir(parents=True)
            skill.write_text('---\nname: core\ndescription: Fixture\n---\n')
            for config_home in ['.codex', '.codex-gm']:
                (home / config_home).mkdir()
                for name in ['config.toml', 'lean.config.toml', 'full.config.toml']:
                    (home / config_home / name).write_text('model="fixture"\n')
            policy = {'skill_roots': ['.agents/skills'], 'required_skill_names': ['core'], 'optional_skill_names': [], 'codex_homes': ['.codex', '.codex-gm']}
            changes = discovery.plan(home, policy)
            self.assertEqual(len(changes), 6)
            for path, (_, content) in changes.items():
                path.write_text(content)
            self.assertEqual(discovery.plan(home, policy), {})

    def test_optional_canonical_category_route_is_also_disabled(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            source = home / '.cursor/skills/design-and-content/video-creation/SKILL.md'
            source.parent.mkdir(parents=True)
            source.write_text('---\nname: video-creation\ndescription: Fixture\n---\n')
            alias = home / '.agents/skills/video-creation'
            alias.parent.mkdir(parents=True)
            alias.symlink_to(source.parent, target_is_directory=True)
            category_alias = home / '.agents/skills/design-and-content/video-creation'
            category_alias.parent.mkdir(parents=True)
            category_alias.symlink_to(source.parent, target_is_directory=True)
            policy = {'skill_roots': ['.agents/skills'], 'required_skill_names': [], 'optional_skill_names': ['video-creation']}
            self.assertFalse(discovery.discovery_states(home, policy)[str(source)])
            self.assertFalse(discovery.discovery_states(home, policy)[str(category_alias / 'SKILL.md')])
            self.assertTrue(discovery.discovery_states(home, policy, True)[str(source)])


if __name__ == '__main__':
    unittest.main()
