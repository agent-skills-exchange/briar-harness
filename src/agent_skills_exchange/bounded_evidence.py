#!/usr/bin/env python3
"""Reduce already-saved evidence. No subprocesses, network or file writes."""
import argparse
import email
import email.policy
import json
import math
import re
import sys
from pathlib import Path


def select(data, field):
    value = data
    for part in field.split('.'):
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.isdecimal() and int(part) < len(value):
            value = value[int(part)]
        else:
            return {'availability': 'missing', 'field': field}
    return value


def strict_json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError('duplicate JSON key')
            value[key] = item
        return value
    def nonfinite(value):
        raise ValueError('nonfinite JSON value')
    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError('nonfinite JSON number')
        return number
    return json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite, parse_float=finite_float)


def json_document(raw, json_text=None):
    """Decode one explicitly named JSON text field; never guess an envelope."""
    data = strict_json(raw)
    if json_text is not None:
        if not isinstance(json_text, str) or not json_text:
            raise ValueError('json-text requires a nonempty exact field path')
        embedded = select(data, json_text)
        if not isinstance(embedded, str):
            raise ValueError('json-text field is missing or is not text')
        data = strict_json(embedded)
    return data


def unquote(text):
    kept = []
    lines = text.splitlines()
    for index, line in enumerate(lines):
        # Common mail clients wrap the attribution across several lines.
        if re.match(r'^\s*On ', line, re.I):
            attribution = '\n'.join(lines[index:index + 6])
            if re.search(r'\bwrote:\s*(?:\n|$)', attribution, re.I):
                break
        if re.match(r'^\s*(?:On .+wrote:|[-_]{3,}\s*(?:Original Message|Forwarded message))', line, re.I):
            break
        if line.lstrip().startswith('>'):
            continue
        kept.append(line)
    return '\n'.join(kept).strip()


def render(value, source, limit=4096):
    if type(limit) is not int or limit <= 0:
        raise ValueError('output byte bound must be a positive integer')
    output = json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    if len(output.encode('utf-8')) > limit:
        output = json.dumps({'availability': 'not_returned', 'reason': 'selected evidence exceeds byte limit; narrow fields or range', 'selected_bytes': len(output.encode('utf-8')), 'artifact': str(source)}, ensure_ascii=False)
    if len((output + '\n').encode('utf-8')) > limit:
        output = '{"availability":"not_returned","reason":"summary exceeds byte limit"}'
    if len((output + '\n').encode('utf-8')) > limit:
        raise ValueError('output byte bound is too small for a notice')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-bytes', required=True, type=int)
    parser.add_argument('--output-bytes', required=True, type=int)
    parser.add_argument('source', type=Path, help='Saved source, or - for live stdin; producers remain visible to normal tool gates')
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--fields', nargs='+', help='Exact dotted JSON fields; missing is never zero')
    modes.add_argument('--mail', action='store_true', help='RFC822 .eml; keep plain-text reply, omit quoted history')
    modes.add_argument('--lines', nargs=2, type=int, metavar=('FIRST', 'LAST'), help='Explicit inclusive text range')
    parser.add_argument('--json-text', help='With --fields, decode JSON from this exact envelope field, e.g. content.0.text')
    args = parser.parse_args()
    if args.json_text is not None and not args.fields:
        parser.error('--json-text requires --fields')
    if args.source_bytes <= 0 or args.output_bytes <= 0:
        parser.error('source/output byte bounds must be positive')
    try:
        return reduce_source(args, parser)
    except (OSError, ValueError, TypeError) as error:
        try:
            print(render({'availability': 'not_returned', 'reason': str(error)}, args.source, args.output_bytes))
        except ValueError:
            pass  # No JSON notice can fit the explicitly chosen tiny bound.
        return 2


def reduce_source(args, parser):
    live = str(args.source) == '-'
    source = '<stdin>' if live else args.source.resolve()
    if live:
        # Bound acquisition too. Reject excess input rather than returning a
        # misleading selection from a silently truncated document.
        data = sys.stdin.buffer.read(args.source_bytes + 1)
        if len(data) > args.source_bytes:
            print(render({'availability': 'not_returned', 'reason': 'live input exceeds selected acquisition bound; reduce at source'}, source, args.output_bytes))
            return 2
        raw = data.decode('utf-8')
    else:
        with args.source.open('rb') as stream:
            data = stream.read(args.source_bytes + 1)
        if len(data) > args.source_bytes:
            print(render({'availability': 'not_returned', 'reason': 'source exceeds selected acquisition bound'}, source, args.output_bytes))
            return 2
        raw = data.decode('utf-8')
    if args.fields:
        try:
            data = json_document(raw, args.json_text)
        except (ValueError, TypeError) as error:
            print(render({'availability': 'not_returned', 'reason': str(error)}, source, args.output_bytes))
            return 2
        value = {field: select(data, field) for field in args.fields}
    elif args.mail:
        message = email.message_from_string(raw, policy=email.policy.default)
        body = message.get_body(preferencelist=('plain',)) if message.is_multipart() else message
        text = body.get_content() if body and body.get_content_type() == 'text/plain' else None
        value = {'subject': str(message.get('Subject', '')), 'from': str(message.get('From', '')), 'date': str(message.get('Date', '')), 'reply': unquote(text) if text is not None else {'availability': 'unavailable', 'reason': 'no plain-text body'}}
    else:
        first, last = args.lines
        if first < 1 or last < first:
            parser.error('line range must satisfy 1 <= FIRST <= LAST')
        if last > len(raw.splitlines()):
            raise ValueError('text range exceeds source line count')
        value = {'artifact': str(source), 'range': [first, last], 'text': '\n'.join(raw.splitlines()[first-1:last])}
    print(render(value, source, args.output_bytes))


if __name__ == '__main__':
    raise SystemExit(main())
