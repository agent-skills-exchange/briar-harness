"""Pure profile proposal boundaries; no host configuration, service or model calls."""
import copy
import math
import tomllib
import unittest
from agent_skills_exchange import profiles
from agent_skills_exchange.profile_toml import render_profile


def policy(**changes):
    value = dict(optional_plugins=[], full_profile_plugins=[])
    value.update(changes)
    return value


class ProfileBoundaries(unittest.TestCase):
    def test_explicit_paths_and_named_optional_surfaces(self):
        value = policy(optional_plugins=['selected', 'excluded'], full_profile_plugins=['selected'],
                       required_plugins=['management'], optional_apps=['optional'], required_apps=['required'],
                       full_profile_mcp_servers=['runtime'], request_only_subagents=True,
                       request_only_features=['image_generation'])
        before = copy.deepcopy(value)
        result = profiles.profiles(value, ['catalogue/example/SKILL.md'])
        for name, enabled in (('lean', False), ('full', True)):
            document = tomllib.loads(result[name])
            self.assertIs(document['plugins']['management']['enabled'], True)
            self.assertIs(document['plugins']['selected']['enabled'], enabled)
            self.assertIs(document['plugins']['excluded']['enabled'], False)
            self.assertIs(document['apps']['required']['enabled'], True)
            self.assertIs(document['apps']['optional']['enabled'], enabled)
            self.assertIs(document['mcp_servers']['runtime']['enabled'], enabled)
            self.assertIs(document['agents']['enabled'], enabled)
            self.assertIs(document['features']['image_generation'], enabled)
            self.assertEqual(document['skills']['config'],
                             [dict(path='catalogue/example/SKILL.md', enabled=enabled)])
        self.assertEqual(value, before)

    def test_required_guidance_cannot_be_demoted(self):
        with self.assertRaisesRegex(ValueError, 'required guidance'):
            profiles.profiles(policy(required_skill_names=['control'], optional_skill_names=['control']), [])

    def test_memory_binding_is_explicit_and_never_guessed(self):
        value = policy(memory_tool_allowlist={'default': ['lookup'], 'full': ['lookup', 'search']})
        with self.assertRaisesRegex(ValueError, 'explicit private memory'):
            profiles.profiles(value, [])
        calls = []
        def memory(document, selection, *, full):
            calls.append(full)
            document.setdefault('mcp_servers', {})['selected-memory'] = {
                'enabled_tools': selection['memory_tool_allowlist']['full' if full else 'default']}
        result = profiles.profiles(value, [], memory_policy=memory)
        self.assertEqual(calls, [False, True])
        self.assertEqual(tomllib.loads(result['full'])['mcp_servers']['selected-memory']['enabled_tools'],
                         ['lookup', 'search'])
        self.assertNotIn('mcp_servers', tomllib.loads(profiles.profiles(policy(), [])['lean']))

    def test_catalog_allowances_are_explicit_not_a_universal_cap(self):
        with self.assertRaisesRegex(ValueError, 'explicit full catalog'):
            profiles.profiles(policy(default_skill_catalog_tokens=1000), [])
        result = profiles.profiles(policy(default_skill_catalog_tokens=1234,
                                         full_skill_catalog_tokens=8765), [])
        self.assertEqual(tomllib.loads(result['lean'])['skills']['max_context_tokens'], 1234)
        self.assertEqual(tomllib.loads(result['full'])['skills']['max_context_tokens'], 8765)
        self.assertNotIn('max_context_tokens', tomllib.loads(profiles.profiles(policy(), [])['lean'])['skills'])

    def test_plugin_allowlist_preserves_approval_and_other_settings(self):
        value = policy(required_plugins=['management'],
                       required_plugin_tool_allowlists={'management': {'server': ['lookup']}})
        document = {'plugins': {'management': {'approval_policy': 'prompt',
                     'mcp_servers': {'server': {'disabled_tools': ['dangerous'], 'timeout': 3}}}}}
        profiles.plugin_tool_allowlists(document, value)
        self.assertEqual(document['plugins']['management']['approval_policy'], 'prompt')
        server = document['plugins']['management']['mcp_servers']['server']
        self.assertEqual(server, dict(disabled_tools=['dangerous'], timeout=3,
                                     enabled=True, enabled_tools=['lookup']))

    def test_allowlist_conflicts_and_invalid_identifiers_fail(self):
        for names in (['denied'], ['same', 'same'], ['bad-tool'], [], 'lookup'):
            value = policy(required_plugins=['management'],
                           required_plugin_tool_allowlists={'management': {'server': names}})
            document = {'plugins': {'management': {'mcp_servers': {'server': {'disabled_tools': ['denied']}}}}}
            with self.subTest(names=names), self.assertRaises(ValueError):
                profiles.plugin_tool_allowlists(document, value)

    def test_frontmatter_changes_only_requestability(self):
        original = '---\nname: example\ndescription: Fixture\n---\n# Original body\n'
        result = profiles.frontmatter_requestable(original)
        self.assertTrue(result.endswith('# Original body\n'))
        self.assertIn('disable-model-invocation: true', result)
        self.assertEqual(profiles.frontmatter_requestable(result), result)
        with self.assertRaises(ValueError):
            profiles.frontmatter_requestable('No frontmatter')

    def test_overrides_update_paths_without_permission_changes(self):
        document = dict(skills=dict(config=[dict(path='existing', enabled=True, permission='prompt')]))
        profiles.overrides(document, ['existing', 'new'], False)
        self.assertEqual(document['skills']['config'], [dict(path='existing', enabled=False, permission='prompt'),
                                                       dict(path='new', enabled=False)])

    def test_serializer_roundtrip_quoted_unicode_and_nested_tables(self):
        document = {'plugins': {'name.@"\n🪻': {'enabled': True}},
                    'skills': {'config': [{'path': 'a\\b\n"🪻', 'enabled': False,
                                            'metadata': {'source': 'fixture'}},
                                           {'path': 'second', 'enabled': True}]},
                    'empty': [], 'empty_table': {}, 'numbers': [1, 2.5]}
        before = copy.deepcopy(document)
        self.assertEqual(tomllib.loads(render_profile(document)), before)
        self.assertEqual(document, before)

    def test_serializer_rejects_non_toml_or_nonfinite_values(self):
        for value in (None, float('nan'), float('inf'), object(), [{'x': True}, 'mixed']):
            with self.subTest(value=type(value)), self.assertRaises(ValueError):
                render_profile({'invalid': value})
        with self.assertRaises(ValueError):
            render_profile({1: 'non-string key'})

    def test_no_model_or_host_controls_are_copied(self):
        result = profiles.profiles(policy(default_model_routes={'private': {'model': 'fixture'}},
                                         codex_homes=['private'], required_mcp_servers=['private-control']), [])
        for text in result.values():
            self.assertNotIn('private-control', text)
            self.assertNotIn('fixture', text)
            self.assertNotIn('default_model_routes', text)
