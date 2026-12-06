#!/usr/bin/env python3
"""Batch saved JSON fields or text ranges; reuse a source-bound receipt.

No network or producer command execution. Receipt freshness concerns local
snapshots only; callers must separately establish remote freshness.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile

from . import bounded_evidence as bounded
from .evidence_limits import EvidenceLimits

def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_bounded(path, limit):
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('source exceeds acquisition limit; reduce at source')
    return raw


def build(plan_path, *, limits):
    limits.validate()
    plan_raw = read_bounded(plan_path, limits.metadata_bytes)
    plan = bounded.json_document(plan_raw)
    if not isinstance(plan, dict):
        raise ValueError('plan must be an object')
    deadline = plan.get('valid_until_utc')
    if deadline is not None:
        if not isinstance(deadline, str) or not deadline:
            raise ValueError('freshness deadline must be an explicit timestamp')
        expires = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
        if expires.tzinfo is None:
            raise ValueError('freshness deadline requires an explicit timezone')
        if datetime.now(timezone.utc) >= expires:
            raise ValueError('freshness deadline expired; reacquire evidence deliberately')
    sources = plan['sources']
    if not isinstance(sources, list) or not 1 <= len(sources) <= limits.max_sources:
        raise ValueError('plan exceeds selected source count or has no sources')
    selections, provenance, total = {}, [], 0
    for source in sources:
        if not isinstance(source, dict):
            raise ValueError('sources must be objects')
        name = source['name']
        if not isinstance(name, str) or not name or name in selections:
            raise ValueError('source names must be unique nonempty strings')
        path = Path(source['path'])
        path = (plan_path.parent / path).resolve() if not path.is_absolute() else path.resolve()
        if ('fields' in source) == ('lines' in source):
            raise ValueError('each source requires exactly one selector: fields or lines')
        fields = source.get('fields')
        line_range = source.get('lines')
        json_text = source.get('json_text')
        if 'json_text' in source and (fields is None or not isinstance(json_text, str) or not json_text):
            raise ValueError('json_text requires JSON fields and a nonempty exact envelope path')
        if fields is not None:
            if not isinstance(fields, list) or not 1 <= len(fields) <= limits.max_fields or not all(isinstance(f, str) and f for f in fields):
                raise ValueError('JSON source requires exact fields within selected count')
        else:
            if (not isinstance(line_range, list) or len(line_range) != 2
                    or not all(type(n) is int for n in line_range)
                    or not 1 <= line_range[0] <= line_range[1]):
                raise ValueError('text source requires inclusive lines [FIRST, LAST], 1 <= FIRST <= LAST')
        raw = read_bounded(path, limits.source_bytes)
        total += len(raw)
        if total > limits.batch_bytes:
            raise ValueError('batch exceeds total acquisition limit')
        if fields is not None:
            data = bounded.json_document(raw, json_text)
            selections[name] = {field: bounded.select(data, field) for field in fields}
        else:
            lines = raw.decode('utf-8').splitlines()
            first, last = line_range
            if last > len(lines):
                raise ValueError('text range exceeds source line count; revise the plan')
            selections[name] = {'artifact': str(path), 'range': line_range,
                                'text': '\n'.join(lines[first - 1:last])}
        provenance.append({'name': name, 'path': str(path), 'sha256': digest(raw)})
    evidence = bounded.render(selections, plan_path, limits.output_bytes)
    if json.loads(evidence).get('availability') == 'not_returned':
        raise ValueError('combined selection exceeds selected output bound; narrow the plan')
    return {'version': 1, 'plan_sha256': digest(plan_raw), 'sources': provenance,
            'limits': dict(limits.__dict__),
            'valid_until_utc': deadline, 'scope': 'local snapshots only',
            'evidence': evidence}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--limits-json', required=True, help='Explicit EvidenceLimits object; no automatic resource policy')
    parser.add_argument('--receipt', type=Path)
    parser.add_argument('--reuse', action='store_true', help='Fail explicitly when receipt, sources or freshness changed')
    args = parser.parse_args()
    limits = None
    try:
        limits = EvidenceLimits(**bounded.json_document(args.limits_json))
        limits.validate()
        current = build(args.plan.resolve(), limits=limits)
        if args.reuse:
            if not args.receipt or not args.receipt.is_file():
                raise ValueError('reuse requires an existing receipt')
            saved = bounded.json_document(read_bounded(args.receipt, limits.metadata_bytes))
            if saved != current:
                raise ValueError('receipt stale or modified; rebuild deliberately')
            print(bounded.render({'availability': 'unchanged', 'receipt': str(args.receipt.resolve()),
                                  'scope': current['scope'], 'evidence_repeated': False}, args.plan, limits.output_bytes))
            return 0
        elif args.receipt:
            target = args.receipt.absolute()
            if target.is_symlink() or target.resolve() in [args.plan.resolve()] + [Path(s['path']) for s in current['sources']]:
                raise ValueError('receipt must not overwrite plan or evidence sources')
            payload = json.dumps(current, ensure_ascii=False, allow_nan=False)
            if len(payload.encode('utf-8')) > limits.metadata_bytes:
                raise ValueError('receipt exceeds selected metadata bound')
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=target.parent, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(payload)
            try:
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
        print(current['evidence'])
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        try:
            print(bounded.render({'availability': 'not_returned', 'reason': str(error)}, args.plan, limits.output_bytes if limits else 4096))
        except ValueError:
            pass  # The selected bound cannot even contain an error object.
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
