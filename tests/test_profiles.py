"""Original pure-profile regressions; private plan/write integration stays private."""
import tomllib
import unittest
from agent_skills_exchange import profiles as policy_module

class RequestOnlyAgents(unittest.TestCase):
    def test_required_request_control_cannot_be_disabled_by_optional_policy(self):
        for policy in [{'optional_plugins': ['management'], 'required_plugins': ['management']},
                       {'optional_plugins': [], 'required_apps': ['management'], 'optional_apps': ['management']}]:
            with self.assertRaises(ValueError):
                policy_module.profiles(policy, [])

    def test_request_only_feature_policy_rejects_security_or_arbitrary_flags(self):
        for features in [['shell_tool'], ['memories'], ['image_generation', 'unknown'], 'image_generation']:
            with self.subTest(features=features):
                with self.assertRaises(ValueError):
                    policy_module.profiles({'request_only_features': features}, [])

    def test_optional_node_runtime_restores_in_full(self):
        policy = {'optional_plugins': [], 'full_profile_plugins': [], 'full_profile_mcp_servers': ['node_repl']}
        generated = policy_module.profiles(policy, [])
        self.assertFalse(tomllib.loads(generated['lean'])['mcp_servers']['node_repl']['enabled'])
        self.assertTrue(tomllib.loads(generated['full'])['mcp_servers']['node_repl']['enabled'])

    def test_common_profiles_restore_subagents_explicitly(self):
        policy = {'optional_plugins': [], 'full_profile_plugins': [], 'request_only_subagents': True}
        generated = policy_module.profiles(policy, [])
        self.assertFalse(tomllib.loads(generated['lean'])['agents']['enabled'])
        self.assertTrue(tomllib.loads(generated['full'])['agents']['enabled'])

    def test_disabled_policy_preserves_prior_behavior(self):
        generated = policy_module.profiles({'optional_plugins': [], 'full_profile_plugins': []}, [])
        self.assertNotIn('agents', tomllib.loads(generated['lean']))
