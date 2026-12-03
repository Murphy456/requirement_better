"""Check the final static site, including legacy URLs, resources and anchors."""
from __future__ import annotations
import argparse
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote

SITE = Path(__file__).resolve().parents[1]


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.refs = []
        self.feed(text)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if attrs.get('id'):
            self.ids.add(attrs['id'])
        # SEO declarations are not navigable reading links or fetched assets.
        if tag == 'link' and attrs.get('rel') in {'canonical', 'alternate'}:
            return
        for name in ['href', 'src', 'poster']:
            if attrs.get(name):
                self.refs.append(attrs[name])


def verify(directory, base):
    catalog = json.loads((SITE / '.generated/catalog.json').read_text())
    manifest = json.loads((SITE / '.generated/publish-manifest.json').read_text())
    selected = {item['file'] for item in manifest['files']}
    portal = {route['route'] + 'index.html' for route in catalog['routes']}
    technical = {'404.html', 'sitemap.xml', 'sitemap.xsl', 'favicon.svg', 'reader.css', '.nojekyll', 'build-info.json'}
    errors, external = [], set()
    files = {str(p.relative_to(directory)): p for p in directory.rglob('*') if p.is_file()}
    for rel in selected | portal:
        if rel not in files:
            errors.append('Missing published target: ' + rel)
    for rel in files:
        if rel not in selected | portal | technical and not rel.startswith('assets/'):
            errors.append('Outside publishing list: ' + rel)
    documents = {rel: Document(p.read_text()) for rel, p in files.items() if rel.endswith('.html')}
    checked = 0
    for rel, document in documents.items():
        for ref in document.refs:
            parsed = urlsplit(urljoin('https://reading.invalid' + base + rel, ref))
            if parsed.scheme not in {'http', 'https'}:
                continue
            own_public_url = parsed.netloc == 'murphy456.github.io' and parsed.path.startswith(base)
            if parsed.netloc != 'reading.invalid' and not own_public_url:
                external.add(parsed.scheme + '://' + parsed.netloc)
                continue
            target = unquote(parsed.path)
            if not target.startswith(base):
                errors.append(rel + ': reference escapes project prefix: ' + ref)
                continue
            target = target[len(base):]
            if not target or target.endswith('/'):
                target += 'index.html'
            elif target not in files and target + '/index.html' in files:
                target += '/index.html'
            checked += 1
            if target not in files:
                errors.append(rel + ': missing link or asset: ' + ref)
            elif parsed.fragment and target in documents and unquote(parsed.fragment) not in documents[target].ids:
                errors.append(rel + ': missing anchor: ' + ref)
    baseline = SITE.parent / '08_项目维护/课程改版/静态阅读站/实施记录/发布前基线.json'
    if baseline.exists():
        for rel in json.loads(baseline.read_text())['legacy_files']:
            if rel not in files:
                errors.append('Legacy URL no longer available: ' + rel)
    return {
        'accepted': not errors, 'files': len(files), 'html_pages': len(documents),
        'internal_references_checked': checked, 'external_origins_not_live_tested': sorted(external),
        'errors': errors,
        'index_sha256': hashlib.sha256((directory / 'index.html').read_bytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, default=SITE / 'build')
    parser.add_argument('--base-url', default='/requirement_better/')
    parser.add_argument('--report', type=Path)
    options = parser.parse_args()
    result = verify(options.directory, options.base_url)
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if options.report:
        options.report.parent.mkdir(parents=True, exist_ok=True)
        options.report.write_text(text)
    print(text)
    raise SystemExit(0 if result['accepted'] else 1)


if __name__ == '__main__':
    main()
