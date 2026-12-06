"""Pure profile proposals from explicit policy; no home, model, memory or write defaults."""
from __future__ import annotations
import re
from .profile_toml import render_profile

def frontmatter_requestable(text):
    match = re.match(r'\A---\r?\n(.*?)\r?\n---', text, re.S)
    if not match:
        raise ValueError('optional skill lacks YAML frontmatter')
    block = match.group(1)
    if re.search(r'^disable-model-invocation:', block, re.M):
        block = re.sub(r'^disable-model-invocation:.*$', 'disable-model-invocation: true', block, flags=re.M)
    else:
        block += '\ndisable-model-invocation: true'
    return text[:match.start(1)] + block + text[match.end(1):]

def overrides(document, skill_paths, enabled):
    if 'skills' not in document:
        document['skills'] = {}
    if 'config' not in document['skills']:
        document['skills']['config'] = []
    entries = document['skills']['config']
    existing = {entry['path']: entry for entry in entries}
    for path in skill_paths:
        if path in existing:
            existing[path]['enabled'] = enabled
        else:
            entry = {}
            entry['path'] = path
            entry['enabled'] = enabled
            entries.append(entry)

def request_only_features(policy):
    features = policy.get('request_only_features', [])
    if not isinstance(features, list) or any(name != 'image_generation' for name in features):
        raise ValueError('request-only features may only select image_generation')
    return features

def plugin_tool_allowlists(document, policy):
    """Apply shared plugin-server allowlists without weakening approval settings."""
    allowlists = policy.get('required_plugin_tool_allowlists', {})
    if not isinstance(allowlists, dict):
        raise ValueError('plugin tool allowlists must be a mapping')
    for plugin, servers in allowlists.items():
        if plugin not in policy.get('required_plugins', []) or not isinstance(servers, dict) or not servers:
            raise ValueError('allowlist must name a required plugin and server')
        item = document['plugins'][plugin]
        if 'mcp_servers' not in item:
            item['mcp_servers'] = {}
        for server, names in servers.items():
            if not isinstance(server, str) or not server or not isinstance(names, list) or not names:
                raise ValueError('server allowlist must be nonempty')
            if any(not isinstance(name, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) for name in names) or len(names) != len(set(names)):
                raise ValueError('tool names must be unique identifiers')
            if server not in item['mcp_servers']:
                item['mcp_servers'][server] = {}
            config = item['mcp_servers'][server]
            if set(config.get('disabled_tools', [])) & set(names):
                raise ValueError('requested tools conflict with an existing denylist')
            config['enabled'] = True
            config['enabled_tools'] = names

def profiles(policy, paths, *, memory_policy=None):
    if set(policy.get('required_skill_names', [])) & set(policy.get('optional_skill_names', [])):
        raise ValueError('policy attempts to demote required guidance')
    if 'memory_tool_allowlist' in policy and not callable(memory_policy):
        raise ValueError('explicit private memory policy adapter required')
    if policy.get('default_skill_catalog_tokens') and 'full_skill_catalog_tokens' not in policy:
        raise ValueError('explicit full catalog allowance required')
    if set(policy.get('required_plugins', [])) & set(policy.get('optional_plugins', [])):
        raise ValueError('request control cannot also be an optional plugin')
    if set(policy.get('required_apps', [])) & set(policy.get('optional_apps', [])):
        raise ValueError('request control cannot also be an optional app')
    result = {}
    for name, enabled in [('lean', False), ('full', True)]:
        document = {}
        features = request_only_features(policy)
        if features:
            document['features'] = {}
            for feature in features:
                document['features'][feature] = enabled
        if policy.get('request_only_subagents', False):
            document['agents'] = {}
            document['agents']['enabled'] = enabled
        document['plugins'] = {}
        for plugin in policy['optional_plugins']:
            item = {}
            item['enabled'] = enabled and plugin in policy['full_profile_plugins']
            document['plugins'][plugin] = item
        for plugin in policy.get('required_plugins', []):
            document['plugins'][plugin] = {}
            document['plugins'][plugin]['enabled'] = True
        plugin_tool_allowlists(document, policy)
        if policy.get('optional_apps') or policy.get('required_apps'):
            document['apps'] = {}
            for app in policy['optional_apps']:
                document['apps'][app] = {}
                document['apps'][app]['enabled'] = enabled
            for app in policy.get('required_apps', []):
                document['apps'][app] = {}
                document['apps'][app]['enabled'] = True
        if policy.get('full_profile_mcp_servers'):
            document['mcp_servers'] = {}
            for server in policy['full_profile_mcp_servers']:
                document['mcp_servers'][server] = {}
                document['mcp_servers'][server]['enabled'] = enabled
        overrides(document, paths, enabled)
        if 'memory_tool_allowlist' in policy:
            memory_policy(document, policy, full=enabled)
        if policy.get('default_skill_catalog_tokens'):
            document['skills']['max_context_tokens'] = (
                policy['full_skill_catalog_tokens'] if enabled
                else policy['default_skill_catalog_tokens'])
        result[name] = render_profile(document)
    return result
