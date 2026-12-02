"""Validate delivered source/asset relations; browser and editorial evidence stay separate."""
from pathlib import Path
from urllib.parse import urlsplit,unquote
import argparse,csv,hashlib,json,re
from html.parser import HTMLParser
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]

class Links(HTMLParser):
  def __init__(self):super().__init__();self.links=[];self.ids=set()
  def handle_starttag(self,tag,attrs):
    a=dict(attrs)
    if a.get('id'):self.ids.add(a['id'])
    for key in ['href','src']:
      if a.get(key):self.links.append(a[key])

def check_link(path,url):
  if urlsplit(url).scheme:return
  base,separator,anchor=url.partition('#')
  destination=path.parent/unquote(base) if base else path
  assert destination.exists(),(str(path),url)
  if separator and anchor and destination.suffix=='.html':
    target=Links();target.feed(destination.read_text())
    assert unquote(anchor) in target.ids,(str(path),url,'missing anchor')

def check_document(path):
  if path.suffix=='.md':
    for url in re.findall(r'\[[^\]\n]*\]\(([^)\n]+)\)',path.read_text()):check_link(path,url)
  elif path.suffix=='.html':
    parser=Links();parser.feed(path.read_text())
    for url in parser.links:check_link(path,url)
  elif path.suffix=='.svg':ET.parse(path)

def main():
  args=argparse.ArgumentParser();args.add_argument('--allow-pending-browser',action='store_true');opts=args.parse_args()
  plans=json.loads((ROOT/'topics.json').read_text()); assert len({p['id'] for p in plans})==len(plans)
  mapping=list(csv.DictReader((ROOT.parent/'08_项目维护/课程改版/图文实战指南/旧课映射.csv').open()))
  assert len(mapping)==30 and len({r['old_lesson_id'] for r in mapping})==30
  assert {r['primary_topic_id'] for r in mapping}=={p['id'] for p in plans}
  built=[];cards=0;pending=[]
  for plan in plans:
    folder=ROOT/'topics'/plan['id']
    if not (folder/'source.md').exists():continue
    delivery=json.loads((folder/'delivery.json').read_text())
    for name,digest in delivery['source_hashes'].items():assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest,(plan['id'],name,'stale output')
    for name,digest in delivery['build_hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,(plan['id'],name,'stale build')
    for name,digest in delivery['artifact_hashes'].items():assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest,(plan['id'],name,'edited generated file')
    assert delivery['published'] is False and delivery['reader_validated'] is False
    for path in folder.rglob('*'):
      check_document(path)
    for page in delivery['card_pages']:
      assert (folder/page['png']).exists(),(plan['id'],'card not rendered',page['png']);cards+=1
    browser_record=folder/'browser-check.json'
    if browser_record.exists():
      record=json.loads(browser_record.read_text())
      assert {v['width'] for v in record['viewports']}=={390,1280}
      assert all(v.get('answer_toggle') and v.get('toc') and not v.get('overflow') for v in record['viewports'])
      assert hashlib.sha256((folder/'article.html').read_bytes()).hexdigest()==record['article_sha256']
      assert {(c['file'],c['html']) for c in record['cards']}=={(c['png'],c['html']) for c in delivery['card_pages']},'browser card set differs from delivery'
      for card in record['cards']:
        assert hashlib.sha256((folder/card['file']).read_bytes()).hexdigest()==card['png_sha256']
        assert hashlib.sha256((folder/card['html']).read_bytes()).hexdigest()==card['html_sha256'],'stale browser card HTML'
      assert record.get('screenshots'),'missing actual screenshot records'
      for name,digest in record['screenshots'].items():
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==digest,'stale or missing browser screenshot'
    else:
      pending.append(plan['id'])
    image_record=folder/'image-check.json'
    if image_record.exists():
      image_data=json.loads(image_record.read_text())
      assert image_data['exporter'] in ['tools/export_images.py','tools/render.py']
      assert hashlib.sha256((ROOT/image_data['exporter']).read_bytes()).hexdigest()==image_data['exporter_sha256']
      assert {c['file'] for c in image_data['cards']}=={c['png'] for c in delivery['card_pages']}
      for card in image_data['cards']:
        assert hashlib.sha256((folder/card['file']).read_bytes()).hexdigest()==card['png_sha256']
        html_path=folder/card['file'].replace('.png','.html')
        assert hashlib.sha256(html_path.read_bytes()).hexdigest()==card['html_sha256']
    built.append(plan['id'])
  for path in [ROOT/'index.html',*ROOT.glob('*.md'),ROOT.parent/'README.md',ROOT.parent/'course-map.html',ROOT.parent/'08_项目维护/课程改版/图文实战指南/任务索引.md']:
    check_document(path)
  print(json.dumps({'topics':built,'planned':len(plans),'mapping_rows':30,'rendered_cards':cards,'checks':'sources, links, SVG, image hashes, browser evidence','pending_browser':pending,'accepted':not pending,'scope':'generated-topics-only','scope_complete':len(built)==len(plans)},ensure_ascii=False))
  if pending and not opts.allow_pending_browser:raise SystemExit(2)

if __name__=='__main__':main()
