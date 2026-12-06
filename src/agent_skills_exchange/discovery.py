"""Explicit-layout local discovery and pure configuration proposals, not admission."""

import json
from pathlib import Path
import re
import tomllib


def validate_layout(policy):
    if not isinstance(policy, dict):
        raise ValueError('layout must be an object')
    for key in ('skill_roots', 'codex_homes', 'optional_plugin_skill_globs'):
        paths = policy.get(key, [])
        if not isinstance(paths, list):
            raise ValueError('layout paths must be lists')
        for value in paths:
            if not isinstance(value, str) or not value or Path(value).is_absolute() or '..' in Path(value).parts:
                raise ValueError('layout paths must be relative without parent traversal')
    pairs = policy.get('host_loader_pairs', [])
    if not isinstance(pairs, list):
        raise ValueError('host loader pairs must be a list')
    for pair in pairs:
        if not isinstance(pair, dict) or set(pair) != {'loader_root', 'package_root'}:
            raise ValueError('explicit loader/public dependency pair required')
        validate_layout({'skill_roots': list(pair.values())})
    for key in ('required_skill_names', 'optional_skill_names'):
        names = policy.get(key, [])
        if (not isinstance(names, list) or
                any(not isinstance(n, str) or not n or '/' in n or n in {'.', '..'} for n in names) or
                len(set(names)) != len(names)):
            raise ValueError('unique skill names required')

def entrypoints(home, policy):
    validate_layout(policy)
    result = {}
    for relative in policy['skill_roots']:
        root = home / relative
        if not root.is_dir():
            continue
        for path in sorted(root.glob('*/SKILL.md')):
            if not path.parent.name.startswith('.') and path.is_file():
                result.setdefault(path.parent.name, []).append(path)
    # Explicit loader/public dependency pairs belong to the supplied host layout.
    for pair in policy.get('host_loader_pairs', []):
        host, public = home / pair['loader_root'], home / pair['package_root']
        for path in sorted(host.glob('*/SKILL.md')):
            name = path.parent.name
            if path.is_file() and (public / name / 'SKILL.md').is_file():
                result[name] = [path] + [p for p in result.get(name, []) if p != path]
    return result

def discovery_states(home, policy, full=False):
    """Select one alias per installed name; package trees are not catalogues."""
    aliases = entrypoints(home, policy)
    required = set(policy['required_skill_names'])
    optional = set(policy['optional_skill_names'])
    if required & optional:
        raise ValueError('required and optional skills overlap')
    missing = required - set(aliases)
    if missing:
        raise ValueError('required skill missing: ' + ', '.join(sorted(missing)))
    states = {}
    package_names = set()
    package_paths = []
    for relative in policy['skill_roots']:
        packages = home / relative / 'packages'
        if packages.is_dir():
            for path in sorted(packages.rglob('SKILL.md')):
                if path.is_file():
                    states[str(path)] = False
                    package_paths.append(path)
                    package_names.add(path.parent.name)
    selected_owners = {}
    for name in sorted(required | optional | package_names):
        paths = aliases.get(name, [])
        if not paths:
            continue
        owner = paths[0].resolve()
        enabled = name in required or (full and name in optional)
        selected_owners[owner] = enabled
        # Codex canonicalises aliases: a false override on the same physical
        # owner also hides the chosen alias. Equal owners must agree.
        for path in paths:
            states[str(path)] = enabled if path.resolve() == owner else False
            states[str(path.resolve())] = enabled if path.resolve() == owner else False
    # A native scan may reach the canonical category path without using an
    # alias at all. Give that path the same optional/core decision as its owner.
    for owner, enabled in selected_owners.items():
        states[str(owner)] = enabled
    for path in package_paths:
        if path.resolve() in selected_owners:
            states[str(path)] = selected_owners[path.resolve()]
    # Category directories can contain symlinked skills as well as root aliases.
    # Enumerate those logical routes without following a directory cycle or
    # descending into a skill's scripts/resources. Codex reports canonical paths,
    # but enablement can depend on the logical discovery route.
    managed = required | optional | package_names

    def routes(directory, ancestors=frozenset()):
        canonical = directory.resolve()
        if canonical in ancestors:
            return
        skill = directory / 'SKILL.md'
        if skill.is_file():
            yield skill
            return
        for child in sorted(directory.iterdir()):
            if not child.name.startswith('.') and child.is_dir():
                yield from routes(child, ancestors | {canonical})

    for relative in policy['skill_roots']:
        root = home / relative
        if not root.is_dir():
            continue
        for path in routes(root):
            if path.parent.name in managed or 'packages' in path.relative_to(root).parts:
                states[str(path)] = selected_owners.get(path.resolve(), False)
    # Keep discovery-only repair aligned with the generator's existing policy
    # for optional vendor bodies, without editing caches or enabling plugins.
    for pattern in policy.get('optional_plugin_skill_globs', []):
        for path in home.glob(pattern):
            if path.is_file():
                states[str(path)] = full
    return states

def repair_text(text, states):
    """Preserve all other configuration, comments and per-skill fields."""
    original = tomllib.loads(text)
    entries = original.get('skills', {}).get('config', [])
    paths = [entry['path'] for entry in entries]
    if len(paths) != len(set(paths)):
        raise ValueError('duplicate configuration path; reconcile before repair')
    # Empty generated profiles need no discovery table or normalisation.
    if not states:
        return text
    seen = set()
    block_pattern = re.compile(r'^\[\[skills\.config\]\][^\n]*\n.*?(?=^\[|\Z)', re.M | re.S)

    def replace(match):
        block = match.group(0)
        item = tomllib.loads(block)['skills']['config'][0]
        path = item['path']
        if path not in states:
            return block
        seen.add(path)
        value = 'true' if states[path] else 'false'
        enabled = re.compile(r'^(enabled\s*=\s*)(?:true|false)([^\n]*)$', re.M)
        if enabled.search(block):
            return enabled.sub(lambda m: m[1] + value + m[2], block, count=1)
        return block.rstrip('\n') + '\nenabled = ' + value + '\n\n'

    result = block_pattern.sub(replace, text)
    # Refuse nonstandard representations rather than silently appending conflicts.
    if (set(paths) & set(states)) - seen:
        raise ValueError('unsupported skills.config table formatting')
    for path in sorted(set(states) - seen):
        result = result.rstrip('\n') + '\n\n[[skills.config]]\npath = ' + json.dumps(path) + '\nenabled = ' + str(states[path]).lower() + '\n'
    after = tomllib.loads(result)
    expected = dict(original)
    expected['skills'] = dict(original.get('skills', {}))
    expected_entries = [dict(entry) for entry in entries]
    existing = {entry['path']: entry for entry in expected_entries}
    for path, enabled in states.items():
        if path in existing:
            existing[path]['enabled'] = enabled
        else:
            expected_entries.append({'path': path, 'enabled': enabled})
    expected['skills']['config'] = expected_entries
    # Array order is not authority; compare records by path, everything else exactly.
    def normalized(document):
        document = dict(document)
        document['skills'] = dict(document['skills'])
        document['skills']['config'] = sorted(document['skills']['config'], key=lambda x: x['path'])
        return document
    if normalized(after) != normalized(expected):
        raise ValueError('non-discovery configuration changed')
    return result

def plan(home, policy):
    validate_layout(policy)
    changes = {}
    for directory in policy['codex_homes']:
        for filename in ['config.toml', 'lean.config.toml', 'full.config.toml']:
            path = home / directory / filename
            if not path.is_file():
                raise ValueError('missing configuration: ' + str(path))
            before = path.read_text()
            after = repair_text(before, discovery_states(home, policy, filename == 'full.config.toml'))
            if after != before:
                changes[path] = (before, after)
    return changes

def metadata(home, policy):
    rows = []
    for name, paths in sorted(entrypoints(home, policy).items()):
        path = paths[0]
        body = path.read_text()
        header = re.match(r'\A---\r?\n(.*?)\r?\n---', body, re.S)
        if not header:
            continue
        desc = re.search(r'^description:\s*(.*(?:\n[ \t]+[^\n]+)*)', header[1], re.M)
        description = ' '.join(desc[1].strip().lstrip('>-|').split()) if desc else ''
        rows.append({'name': name, 'path': str(path), 'description': description,
                     'mode': 'optional' if name in policy['optional_skill_names'] else 'available'})
    return rows

def plugin_metadata(cache, name, marketplace=None):
    """Resolve one installed namespaced skill; never guess between versions."""
    if not re.fullmatch(r'[A-Za-z0-9_-]+:[A-Za-z0-9_-]+', name):
        raise ValueError('invalid namespaced skill name')
    plugin, skill = name.split(':')
    if marketplace is not None and not re.fullmatch(r'[A-Za-z0-9_-]+', marketplace):
        raise ValueError('invalid plugin marketplace')
    cache = Path(cache)
    matches = {}
    for path in sorted(cache.glob(f'{marketplace or "*"}/{plugin}/*/skills/{skill}/SKILL.md')):
        if path.is_file():
            matches[path.resolve()] = path
    if len(matches) > 1:
        raise ValueError('ambiguous installed plugin versions for ' + name)
    return [{'name': name, 'path': str(path), 'description': '',
             'mode': 'installed-plugin; enablement and active-chat reload unproven'}
            for path in matches.values()]


def main(argv=None):
    import argparse
    from .dependencies import read_json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--layout', type=Path)
    parser.add_argument('--plugin-cache', type=Path)
    parser.add_argument('--marketplace')
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--name')
    action.add_argument('--query')
    action.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.name and ':' in args.name:
            if args.plugin_cache is None:
                raise ValueError('explicit plugin cache required')
            rows = plugin_metadata(args.plugin_cache, args.name, args.marketplace)
        else:
            if args.layout is None:
                raise ValueError('explicit layout required')
            layout = read_json(args.layout)
            validate_layout(layout)
            if args.check:
                changes = plan(args.base, layout)
                print(json.dumps({'drift_files': len(changes), 'paths': [str(p) for p in changes]}))
                return 1 if changes else 0
            rows = metadata(args.base, layout)
            if args.name:
                rows = [r for r in rows if r['name'] == args.name]
            else:
                words = args.query.lower().split()
                rows = [r for r in rows if any(w in (r['name']+' '+r['description']).lower() for w in words)]
        total = len(rows)
        rows = rows[:8]
        # Preserve the existing lookup response bound; complete API data remains
        # available locally, never silently described as fully displayed.
        result = {'matches': total, 'skills': rows, 'returned': len(rows)}
        while rows and len(json.dumps(result, ensure_ascii=True).encode()) > 4000:
            rows.pop()
            result['returned'] = len(rows)
        print(json.dumps(result, ensure_ascii=True))
        return 0 if total else 1
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        print(json.dumps({'error': 'discovery_inputs_invalid', 'grants_authority': False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
