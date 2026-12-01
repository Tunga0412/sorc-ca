"""Require the public Shortages JSON to match the source-validated artifact."""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
import re
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

URL = 'https://sorc.ca/data/consolidated.json'


def check(raw: bytes, expected_sha: str) -> dict:
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError('Hosted JSON does not match the validated artifact')
    data = json.loads(raw)
    if data.get('schema_version') != 2 or data.get('source_audit', {}).get('passed') is not True:
        raise ValueError('Hosted JSON has no accepted source audit')
    return {'snapshot': data['latest_snapshot'], 'reports': len(data['records']), 'sha256': expected_sha}


def fetch(url: str) -> bytes:
    request = Request(url, headers={'Cache-Control': 'no-cache', 'Accept-Encoding': 'gzip',
                                   'User-Agent': 'SORC Shortages deployment check'})
    with urlopen(request, timeout=30) as response:
        raw = response.read()
        return gzip.decompress(raw) if response.headers.get('Content-Encoding') == 'gzip' else raw


def verify(expected_sha: str, *, attempts: int = 8, delay_seconds: float = 10,
           get=fetch, sleep=time.sleep) -> dict:
    if not re.fullmatch('[0-9a-f]{64}', expected_sha) or attempts < 1:
        raise ValueError('Invalid expected artifact hash or attempt count')
    url = URL + '?shortages_artifact=' + expected_sha
    for attempt in range(1, attempts + 1):
        try:
            return check(get(url), expected_sha)
        except (ValueError, URLError, TimeoutError, ConnectionError) as exc:
            print(f'Hosted Shortages check {attempt}/{attempts}: {exc}', flush=True)
            if attempt == attempts:
                raise RuntimeError('Published Shortages data did not match the validated artifact') from exc
            sleep(delay_seconds)
    raise AssertionError('No deployment check was attempted')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-sha', required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.expected_sha), sort_keys=True))


if __name__ == '__main__':
    main()
