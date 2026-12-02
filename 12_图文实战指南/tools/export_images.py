"""Typeset actual PNGs with MuPDF when browser export is unavailable.

This is a separate image layout, never evidence of HTML/browser behavior.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import tempfile

import fitz

ROOT = Path(__file__).resolve().parents[1]
CSS = """
body {margin:0;font-family:sans-serif;font-size:36pt;line-height:1.7;color:#203832}
h1 {font-size:54pt;line-height:1.4} h2 {font-size:45pt;line-height:1.5}
h3 {font-size:40pt} p {margin:17pt 0} .eyebrow,.number {font-size:21pt}
.note,figcaption {font-size:24pt;color:#586b68} .note {margin-top:28pt}
table {border-collapse:collapse;font-size:30pt;line-height:1.65;width:100%}
td,th {border:1pt solid #b8cfc1;padding:9pt;vertical-align:top}
th {background-color:#e8f1eb} blockquote {padding:12pt;background-color:#f6ebe2}
img {width:100%} a {color:#195d51}
"""


def export_card(source: Path, target: Path, workspace: Path):
  raw = source.read_text()
  body = re.search(r'<main\b.*?</main>', raw, re.S).group(0)

  def inline_diagram(match):
    diagram_name = f'diagram-{len(list(workspace.glob("diagram-*.png")))}.png'
    diagram = fitz.open(stream=match.group(0).encode(), filetype='svg')
    diagram[0].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False).save(workspace / diagram_name)
    diagram.close()
    return f'<img src="{diagram_name}">'

  body = re.sub(r'<svg\b.*?</svg>', inline_diagram, body, flags=re.S)
  body = re.sub(r'<a\b[^>]*>查看原图</a>', '', body)
  # MuPDF's HTML4 parser reorders unknown HTML5 tags. Normalize containers
  # before parsing so diagrams and reference answers retain source order.
  for tag in ['main', 'article', 'figure', 'details']:
    body = re.sub(rf'<{tag}\b[^>]*>', '<div>', body)
    body = body.replace(f'</{tag}>', '</div>')
  body = re.sub(r'<summary\b[^>]*>', '<h3>', body).replace('</summary>', '</h3>')
  body = re.sub(r'<figcaption\b[^>]*>', '<p class="note">', body).replace('</figcaption>', '</p>')
  story = fitz.Story(html=body, user_css=CSS, archive=fitz.Archive(str(workspace)))
  pdf_path = workspace / 'card.pdf'
  writer = fitz.DocumentWriter(str(pdf_path))
  page_box = fitz.Rect(0, 0, 810, 12000)
  content_box = fitz.Rect(54, 48, 756, 11940)
  story.write(writer, lambda page_number, filled: (page_box, content_box, None))
  writer.close()
  pdf = fitz.open(pdf_path)
  assert len(pdf) == 1, f'{source}: split this semantic section before exporting'
  page = pdf[0]
  blocks = page.get_text('blocks')
  assert blocks, f'{source}: no readable text'
  bottom = max(block[3] for block in blocks) + 48
  # Include images as well as text in the crop; get_text blocks include images.
  page.set_cropbox(fitz.Rect(0, 0, 810, min(bottom, page_box.height)))
  pixmap = page.get_pixmap(matrix=fitz.Matrix(4 / 3, 4 / 3), alpha=False)
  pixmap.save(target)
  result = {'file': str(target.relative_to(source.parent.parent)),
       'width': pixmap.width, 'height': pixmap.height,
       'html_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
       'png_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
       'text_characters': len(page.get_text())}
  pdf.close()
  return result


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument('--topic', required=True)
  options = parser.parse_args()
  folder = ROOT / 'topics' / options.topic
  manifest = json.loads((folder / 'delivery.json').read_text())
  results = []
  with tempfile.TemporaryDirectory() as temporary:
    workspace = Path(temporary)
    for card in manifest['card_pages']:
      results.append(export_card(folder / card['html'], folder / card['png'], workspace))
  record = {'id': options.topic, 'engine': f'MuPDF {fitz.VersionBind}',
       'route': 'independent image typesetting; not a browser screenshot',
       'cards': results, 'browser_checked': False,
              'exporter': 'tools/export_images.py',
       'exporter_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
  (folder / 'image-check.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
  print(json.dumps({'exported': options.topic, 'png_count': len(results), 'browser_checked': False}))


if __name__ == '__main__':
  main()
