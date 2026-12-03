#!/usr/bin/env python3
"""Rank raw paired stem strengths from a local evaluator for the winter Wu/Zi task."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from topk import rank_actions, rank_directions


def rank_request(request, mode='both', k=3):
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
    if mode not in ('both', 'actions', 'directions'):
        raise ValueError('unknown ranking mode')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help='UTF-8 JSON file, or - for stdin')
    parser.add_argument('--mode', choices=['both', 'actions', 'directions'], default='both')
    parser.add_argument('--k', default=3, type=int)
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.input == '-' else Path(args.input).read_text(encoding='utf-8')
        result = rank_request(json.loads(raw), args.mode, args.k)
    except (KeyError, ValueError, TypeError, OSError) as exc:
        parser.exit(2, '输入错误：' + str(exc) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
