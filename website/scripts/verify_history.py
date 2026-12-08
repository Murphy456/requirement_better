"""Check historical authoring inputs, legacy outputs and optional real browser evidence."""
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
import argparse
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[2]
RECORDS=ROOT/'08_项目维护/课程改版/历史课程可读性优化'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def body(raw):
    return raw.split('---',2)[-1] if raw.startswith('---\n') else raw


def slug(value):
    value=re.sub(r'<[^>]+>','',value)
    value=re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',value)
    return re.sub(r'[^\w\-\s]','',value.lower()).replace(' ','-')


def numbers(value):
    value=re.sub(r'\]\([^)]*\)|<[^>]+>','',body(value))
    value=re.sub(r'\bJD\s*v[12]\b','',value)
    value=re.sub(r'(?<![A-Za-z0-9_-])(?:R-[A-Z]+\d+|SRC-\d+|CASE-\d+|MIG-\d+|WO-\d+|CV-\d+|(?:GOAL|BR|REQ|AC|DEC|CR|Q)-\d+|L\d\d\.\d\d|[AEHKMCTSGWR]\d{1,2})(?![A-Za-z0-9_.-])','',value)
    return sorted(re.findall(r'\d+(?:[,.]\d+)*%?',value))


class Document(HTMLParser):
    def __init__(self,text):
        super().__init__();self.ids=[];self.meta={};self.feed(text)
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if attrs.get('id'):self.ids.append(attrs['id'])
        if tag=='meta':self.meta[attrs.get('name')]=attrs.get('content')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--browser',action='store_true');args=parser.parse_args()
    baseline=json.loads((RECORDS/'改写前清单.json').read_text())
    registration=json.loads((ROOT/'website/catalog.json').read_text())['history']
    edited=set(registration['sources']);issues=[];critical=0
    for row in baseline['files']:
        path=ROOT/row['path']
        if row['path'] in edited:
            raw=path.read_text();text=body(raw)
            old=set(row.get('heading_anchors',[]));current=set(re.findall(r'<a id="([^"]+)"',text))
            seen=Counter()
            for heading in re.findall(r'^#{1,6} (.+)$',text,re.M):
                key=slug(heading);n=seen[key];seen[key]+=1;current.add(key+(f'-{n}' if n else ''))
            if old-current:issues.append([row['path'],'old heading anchors missing',sorted(old-current)])
            if 'numeric_facts' in row:
                critical+=1
                actual=Counter(numbers(raw));expected=Counter(row['numeric_facts'])
                if actual!=expected:issues.append([row['path'],'numeric facts changed',dict(expected-actual),dict(actual-expected)])
        elif not row['path'].endswith('.html') and digest(path)!=row['sha256']:
            issues.append([row['path'],'historical archive changed'])
    timings=Counter()
    for name in edited:
        raw=(ROOT/name).read_text()
        if not re.search(r'^id: L\d\d\.\d\d$',raw,re.M):continue
        times=re.findall(r'^## (\d\d):(\d\d)[–—-](\d\d):(\d\d)',raw,re.M)
        slots=[(int(a)*60+int(b),int(c)*60+int(d)) for a,b,c,d in times]
        if not slots or slots[0][0]!=0 or slots[-1][1]!=1500 or not all(a[1]==b[0] for a,b in zip(slots,slots[1:])):
            issues.append([name,'teaching time segments are no longer continuous'])
        timings['candidate' if name.startswith('11_') else 'baseline']+=len(slots)
    delivery=json.loads((RECORDS/'派生成品.json').read_text())
    for key,name in [('generator_sha256','website/scripts/history.mjs'),('catalog_sha256','website/catalog.json'),('css_sha256','website/scripts/history.css'),('controls_sha256','website/scripts/history-controls.js')]:
        if delivery[key]!=digest(ROOT/name):issues.append([name,'stale historical generator input'])
    for name,expected in delivery['inputs'].items():
        if digest(ROOT/name)!=expected:issues.append([name,'stale historical source'])
    for item in delivery['files']:
        if digest(ROOT/item['file'])!=item['sha256']:issues.append([item['file'],'edited generated HTML'])
        if not item['file'].endswith('.html'):continue
        document=Document((ROOT/item['file']).read_text())
        if len(document.ids)!=len(set(document.ids)):issues.append([item['file'],'duplicate HTML anchors'])
        if item['source'].endswith('.md') and document.meta.get('history-source-sha256')!=digest(ROOT/item['source']):
            issues.append([item['file'],'legacy HTML does not match its lecture'])
    if args.browser:
        report=json.loads((RECORDS/'浏览器验收/history-browser-check.json').read_text())
        assert report['accepted'] and not report['real_device'] and not report['reader_validated']
        assert {v['width'] for v in report['viewports']}=={390,1280}
        for viewport in report['viewports']:
            assert len(viewport['lessons'])==60
            assert all(v['toc'] and v['presentation'] and v['notes'] and not v['overflow'] for v in viewport['lessons'])
        for name,expected in report['source_hashes'].items():
            if digest(ROOT/name)!=expected:issues.append([name,'stale browser source'])
        for name,expected in report['screenshots'].items():
            if digest(RECORDS/'浏览器验收'/name)!=expected:issues.append([name,'stale browser screenshot'])
    print(json.dumps({'accepted':not issues,'registered_markdown':len(edited),'legacy_html':len(registration['legacyHtml']),'numeric_sources_checked':critical,'teaching_segments':dict(timings),'errors':issues},ensure_ascii=False,indent=2))
    raise SystemExit(bool(issues))


if __name__=='__main__':main()
