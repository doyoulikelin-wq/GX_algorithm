#!/usr/bin/env python3
"""Rank GX v2.1 inputs offline, or replay a v1 precomputed winter-Wu probe file."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from topk import rank_actions, rank_directions
import universal_backend as universal
from engine_adapter import load_json, MAX_INPUT_BYTES


def rank_request(request, mode='both', k=None):
    if mode not in ('both', 'actions', 'directions'):
        raise ValueError('unknown ranking mode')
    if isinstance(request, dict) and 'schema' in request:
        parsed = universal.inputs(request)
        if k is not None:
            parsed = (*parsed[:2], k, parsed[3])
        natal, rows = universal.calculate_rows(parsed, {})
        for row in [natal, *rows]:
            if mode != 'both':
                row.pop('directions' if mode == 'actions' else 'actions')
        return {'algorithm_version': universal.VERSION, 'natal': natal, 'timeline': rows,
                'source_mode': 'offline_specification_only'}

    rule = json.loads((ROOT / 'rules/topk_winter_wu.json').read_text(encoding='utf-8'))
    if not isinstance(request, dict) or request.get('context') != rule['context']:
        raise ValueError('此版规则接受戊日、子月的增量调候试算。')
    baseline = request['baseline']
    if not isinstance(baseline, dict):
        raise ValueError('baseline 需同时提供 primary 和 secondary。')
    args = baseline['primary'], baseline['secondary'], request['probes'], k
    result = {'rule_id': rule['id'], 'source': rule['source'], 'objectives': rule['objectives']}
    if mode in ('both', 'actions'):
        result['actions'] = rank_actions(*args)
    if mode in ('both', 'directions'):
        result['directions'] = rank_directions(*args)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help='UTF-8 JSON file, or - for stdin')
    parser.add_argument('--mode', choices=['both', 'actions', 'directions'], default='both')
    parser.add_argument('--k', type=int, help='override the request/default K')
    args = parser.parse_args()
    try:
        if args.input == '-':
            raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        else:
            with Path(args.input).open('rb') as stream:
                raw = stream.read(MAX_INPUT_BYTES + 1)
        result = rank_request(load_json(raw), args.mode, args.k)
    except (KeyError, ValueError, TypeError, OSError) as exc:
        parser.exit(2, '输入错误：' + str(exc) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
