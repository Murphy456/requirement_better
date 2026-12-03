"""Verify a deployed revision and the exact checked public artifacts."""
from __future__ import annotations
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request


def read_url(url):
    request = urllib.request.Request(url, headers={
        'Cache-Control': 'no-cache',
        'User-Agent': 'RequirementBetter-PublicationCheck/1.0',
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--site-dir', type=Path, required=True)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--attempts', type=int, default=40)
    options = parser.parse_args()
    base = options.url.rstrip('/') + '/'
    query = '?reading_revision=' + urllib.parse.quote(options.commit)
    observed = None
    for attempt in range(options.attempts):
        try:
            observed = json.loads(read_url(base + 'build-info.json' + query))
            if observed.get('sourceCommit') == options.commit:
                break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            pass
        if attempt + 1 < options.attempts:
            time.sleep(3)
    if not observed or observed.get('sourceCommit') != options.commit:
        raise SystemExit('The expected public revision is not yet visible: ' + options.commit)
    catalog = json.loads(options.catalog.read_text())
    manifest = json.loads(options.manifest.read_text())
    routes = {route['route'] + 'index.html' for route in catalog['routes']}
    routes.update(item['file'] for item in manifest['files'])

    def check(rel):
        address = base + urllib.parse.quote(rel, safe='/') + query
        try:
            actual = hashlib.sha256(read_url(address)).hexdigest()
            expected = hashlib.sha256((options.site_dir / rel).read_bytes()).hexdigest()
            return {'path': rel, 'accepted': actual == expected, 'sha256': actual}
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            return {'path': rel, 'accepted': False, 'error': str(error)}

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
        checked = list(executor.map(check, sorted(routes)))
    errors = [result for result in checked if not result['accepted']]
    report = {'accepted': not errors, 'url': base, 'commit': options.commit,
              'revision_observed': observed, 'checked_paths': len(checked), 'errors': errors}
    text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if options.report:
        options.report.parent.mkdir(parents=True, exist_ok=True)
        options.report.write_text(text)
    print(text)
    raise SystemExit(1 if errors else 0)


if __name__ == '__main__':
    main()
