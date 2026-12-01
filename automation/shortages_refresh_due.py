"""Decide whether this month's accepted Shortages snapshot is still due."""
from __future__ import annotations
import argparse
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo


def assess(data: dict, *, now: datetime, force: bool = False) -> dict:
    if now.utcoffset() is None:
        raise ValueError('The refresh clock must include a timezone')
    today = now.astimezone(ZoneInfo('America/Edmonton')).date()
    value = data.get('latest_snapshot')
    if not value:
        return {'due': True, 'snapshot': None, 'reason': 'No published snapshot'}
    snapshot = date.fromisoformat(value)
    if snapshot > today:
        raise ValueError('Published snapshot is in the future; refusing to mark it current')
    records = data.get('records') or []
    accepted = (data.get('schema_version') == 2
                and data.get('source_audit', {}).get('passed') is True
                and len(records) >= 20000
                and data.get('source_audit', {}).get('source_records') == len(records)
                and data.get('summary', {}).get('total_reports') == len(records))
    if not accepted:
        reason = 'Published data does not have an accepted complete source audit'
    elif force:
        reason = 'Refresh requested by a manual run or publisher change'
    elif snapshot.strftime('%Y-%m') != today.strftime('%Y-%m'):
        reason = 'This month has no accepted snapshot'
    else:
        return {'due': False, 'snapshot': value, 'reason': 'This month already has an accepted snapshot'}
    return {'due': True, 'snapshot': value, 'reason': reason}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=Path('data/consolidated.json'))
    parser.add_argument('--event', choices=['schedule', 'push', 'workflow_dispatch'],
                        default=os.environ.get('GITHUB_EVENT_NAME', 'workflow_dispatch'))
    parser.add_argument('--now', help='Explicit timezone-aware clock for reproducible checks')
    args = parser.parse_args()
    now = datetime.fromisoformat(args.now.replace('Z', '+00:00')) if args.now else datetime.now(timezone.utc)
    data = json.loads(args.dataset.read_text()) if args.dataset.exists() else {}
    decision = assess(data, now=now, force=args.event != 'schedule')
    print(json.dumps(decision, sort_keys=True))
    if output := os.environ.get('GITHUB_OUTPUT'):
        with open(output, 'a', encoding='utf-8') as handle:
            handle.write('due=' + str(decision['due']).lower() + '\n')
    if summary := os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(summary, 'a', encoding='utf-8') as handle:
            handle.write('Shortages refresh: ' + decision['reason'] + '.\n')


if __name__ == '__main__':
    main()
