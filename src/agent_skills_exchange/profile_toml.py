"""Serialize newly generated profile data only; never rewrite existing host TOML."""
from __future__ import annotations
from collections.abc import Mapping
import json
import math
import tomllib


def quoted(value):
    if not isinstance(value, str):
        raise ValueError('profile keys must be strings')
    value.encode('utf-8')
    return json.dumps(value, ensure_ascii=False)


def scalar(value):
    if isinstance(value, str):
        return quoted(value)
    if type(value) is bool:
        return 'true' if value else 'false'
    if type(value) is int:
        return str(value)
    if type(value) is float and math.isfinite(value):
        return repr(value)
    if isinstance(value, list) and all(not isinstance(item, Mapping) for item in value):
        return '[' + ', '.join(scalar(item) for item in value) + ']'
    raise ValueError('unsupported profile value')


def render_profile(document):
    """Preserve generated mapping semantics, including nested tables/arrays of tables."""
    if not isinstance(document, Mapping):
        raise ValueError('profile must be an object')
    lines = ['# Generated catalog proposal; provider, credentials and hooks are not copied.']
    def emit(table, path, array=False):
        if path:
            name = '.'.join(quoted(key) for key in path)
            lines.extend(['', '[[' + name + ']]' if array else '[' + name + ']'])
        for key, value in table.items():
            quoted(key)
            if isinstance(value, Mapping) or (isinstance(value, list) and value and
                                             all(isinstance(item, Mapping) for item in value)):
                continue
            lines.append(quoted(key) + ' = ' + scalar(value))
        for key, value in table.items():
            if isinstance(value, Mapping):
                emit(value, path + [key])
            elif isinstance(value, list) and value and all(isinstance(item, Mapping) for item in value):
                for item in value:
                    emit(item, path + [key], array=True)
    emit(document, [])
    text = '\n'.join(lines) + '\n'
    if tomllib.loads(text) != document:
        raise ValueError('profile serialization changed data')
    return text
