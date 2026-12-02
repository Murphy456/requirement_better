"""Bind real cloud-browser observations to repository artifacts.

This records already-performed checks; it does not operate or simulate a browser.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
  return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument('--topic', required=True)
  parser.add_argument('--observations', required=True, type=Path)
  args = parser.parse_args()
  folder = ROOT / 'topics' / args.topic
  record = json.loads(args.observations.read_text())
  assert record['id'] == args.topic
  assert {v['width'] for v in record['viewports']} == {390, 1280}
  assert all(v['toc'] and v['answer_toggle'] and not v['overflow'] for v in record['viewports'])
  manifest = json.loads((folder / 'delivery.json').read_text())
  assert record['article_sha256'] == digest(folder / 'article.html'), 'Observed article version differs; recheck the rebuilt page'
  expected_cards = [{'file':c['png'], 'html':c['html'], 'png_sha256':digest(folder / c['png']), 'html_sha256':digest(folder / c['html'])} for c in manifest['card_pages']]
  assert record['cards'] == expected_cards, 'Observed card versions differ; recheck current outputs'
  for width in [390, 1280]:
    assert (args.observations.parent / f'{args.topic}-{width}-top.jpg').exists(), 'This observation batch must supply fresh viewport screenshots'
  if record.get('gallery'):
    expected = [c['png'] for purpose in ['full', 'summary'] for c in manifest['card_pages'] if c['purpose'] == purpose]
    images = record['gallery']['images']
    assert [image['src'] for image in images] == expected
    assert all(image['loaded'] and image['natural_width'] > 0 for image in images)
  checks = folder / 'checks'
  checks.mkdir(exist_ok=True)
  copied = []
  for source in args.observations.parent.glob(args.topic + '-*.jpg'):
    name = 'cloud-' + source.name.removeprefix(args.topic + '-')
    shutil.copyfile(source, checks / name)
    copied.append(checks / name)
  for width in [390, 1280]:
    assert (checks / f'cloud-{width}-top.jpg').exists(), 'Capture each actual viewport first'
  record['screenshots'] = {str(p.relative_to(folder)):digest(p) for p in copied}
  (folder / 'browser-check.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
  print(json.dumps({'recorded':args.topic, 'viewports':[390,1280], 'browser_simulated':False}))


if __name__ == '__main__':
  main()
