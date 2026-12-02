"""Build static reading and channel artifacts from Markdown, SVG data and card copy."""
from __future__ import annotations
import hashlib, html, json, math, os, re, subprocess
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
STYLE = (ROOT / 'tools/style.css').read_text()
EDITION = '2026-12-02'

def markdown(text: str) -> str:
  node = os.environ.get('CODEX_PRIMARY_RUNTIME_NODE', 'node')
  return subprocess.check_output([node, str(ROOT / 'tools/markdown.mjs')], input=text.encode()).decode()

def read_source(path: Path):
  raw = path.read_text()
  _, front, body = raw.split('---', 2)
  return yaml.safe_load(front), body.strip()

def diagram(data: dict) -> str:
  esc = html.escape
  parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {data.get("width",720)} {data["height"]}" role="img" aria-label="{esc(data["title"],quote=True)}"><title>{esc(data["title"])}</title>', '<style>text{font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif;fill:#203832} .label{font-size:24px;fill:#586b68}</style>']
  nodes = {n['id']: n for n in data['nodes']}
  for edge in data.get('edges', []):
    a, b = nodes[edge['from']], nodes[edge['to']]
    if 'points' in edge:
      points = edge['points']
    elif a['x'] == b['x']:
      points = [[a['x']+a['w']/2,a['y']+a['h']],[b['x']+b['w']/2,b['y']]]
    else:
      points = [[a['x']+a['w'],a['y']+a['h']/2],[b['x'],b['y']+b['h']/2]]
    parts.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in points)+'" fill="none" stroke="#53716a" stroke-width="3"/>')
    end_x,end_y=points[-1];prev_x,prev_y=points[-2]
    angle=math.atan2(end_y-prev_y,end_x-prev_x)
    arrow_points=[(end_x,end_y),(end_x-14*math.cos(angle)+6*math.sin(angle),end_y-14*math.sin(angle)-6*math.cos(angle)),(end_x-14*math.cos(angle)-6*math.sin(angle),end_y-14*math.sin(angle)+6*math.cos(angle))]
    parts.append('<polygon points="'+' '.join(f'{x},{y}' for x,y in arrow_points)+'" fill="#53716a"/>')
    if edge.get('label'):
      x,y=edge['label_at'];parts.append(f'<text class="label" x="{x}" y="{y}" text-anchor="middle">{esc(edge["label"])}</text>')
  for n in data['nodes']:
    fill = '#e7f1e8' if n.get('accent') else '#fffdf8'
    parts.append(f'<rect x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" rx="12" fill="{fill}" stroke="#a9c3b5" stroke-width="2"/>')
    size=n.get('font',30); lines=n['lines']; first=n['y']+n['h']/2-(len(lines)-1)*size*.7+size*.32
    for k,line in enumerate(lines):parts.append(f'<text x="{n["x"]+n["w"]/2}" y="{first+k*size*1.4}" text-anchor="middle" font-size="{size}">{esc(line)}</text>')
  for note in data.get('notes',[]):parts.append(f'<text class="label" x="{note["x"]}" y="{note["y"]}" text-anchor="{note.get("anchor","middle")}">{esc(note["text"])}</text>')
  parts.append('</svg>');return '\n'.join(parts)+'\n'

def enriched(body: str, folder: Path) -> str:
  rendered=markdown(body)
  def embed(match):
    filename, alt=match.group(1), match.group(2)
    p=folder/filename
    return f'<figure>{p.read_text()}<figcaption>{html.escape(alt)} · <a href="{html.escape(filename)}">查看原图</a></figcaption></figure>'
  rendered=re.sub(r'<p>\s*<img src="([^"]+)" alt="([^"]*)"\s*/?>\s*</p>',embed,rendered)
  rendered=rendered.replace('<table>','<div class="table-wrap" tabindex="0" aria-label="对照表，可横向阅读"><table>').replace('</table>','</table></div>')
  count=0
  def heading(m):
    nonlocal count
    count+=1;return f'<h2 id="part-{count}">{m.group(1)}</h2>'
  return re.sub(r'<h2>(.*?)</h2>',heading,rendered,flags=re.S)

def document(title: str, main: str, card: bool=False) -> str:
  return f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title><style>{STYLE}</style></head><body'+(' class="card-page"' if card else '')+'>'+main+'</body></html>\n'

def channel_copy(meta, body, cards, folder):
  target=folder/'channels';target.mkdir(exist_ok=True)
  identity=f'---\ntopic: {meta["id"]}\nversion: "{meta["version"]}"\nstatus: unpublished-draft\nsource: ../source.md\nreading: ../article.html\nchecks: ../验收记录.md\n---\n\n'
  def local_link(match):
    url=match.group(1)
    if re.match(r'^(https?:|#|data:)',url):return match.group(0)
    path, sep, anchor=url.partition('#')
    return ']('+os.path.relpath(folder/path,target)+(sep+anchor if sep else '')+')'
  channel_body=re.sub(r'\]\(([^)\n]+)\)',local_link,body)
  (target/'wechat.md').write_text(identity+'# '+meta['title']+'\n\n'+channel_body+'\n')
  short=['# '+meta['title'],'\n'+meta['summary'],'\n'+ '\n\n'.join('## '+c['title']+'\n\n'+'\n\n'.join(c['body']) for c in cards)]
  short.append('\n完整专题：同名 HTML。在线链接由发布者配置；尚未发布。案例为教学模拟。')
  (target/'xiaohongshu.md').write_text(identity+'\n'.join(short)+'\n')
  posts=[meta['title']+'。'+meta['summary']]
  for card in cards:
    for i,paragraph in enumerate(card['body']):
      posts.append((card['title']+'：' if i==0 else '')+paragraph+('（'+card['note']+'）' if i==len(card['body'])-1 else ''))
  posts.append('以上是教学模拟中的判断方法。完整推导、边界和自查见同名专题；发布时补入实际完整内容链接，并按账号实际编辑限制核对分段。')
  x=['# X 串文草稿\n']+[f'{i+1}/{len(posts)} '+paragraph for i,paragraph in enumerate(posts)]
  (target/'x.md').write_text(identity+'\n\n'.join(x)+'\n')

def build_topic(plan):
  folder=ROOT/'topics'/plan['id'];meta,body=read_source(folder/'source.md')
  assets=folder/'assets';assets.mkdir(exist_ok=True)
  for name,data in json.loads((folder/'diagrams.json').read_text()).items():(assets/(name+'.svg')).write_text(diagram(data))
  content=enriched(body,folder)
  headings=re.findall(r'<h2 id="([^"]+)">(.*?)</h2>',content,re.S)
  toc='<details class="toc"><summary>本篇导航</summary><ol>'+''.join(f'<li><a href="#{i}">{t}</a></li>' for i,t in headings)+'</ol></details>'
  meta_html=f'<div class="meta"><span>{meta["id"]} · v{meta["version"]}</span><span>需求工程图文实战指南</span><span>案例为教学模拟</span></div>'
  main=f'<div class="frame"><nav class="top"><a href="../../index.html">← 工作问题导航</a><a href="../../index.html#modules">体系索引</a></nav><header><div class="eyebrow">FIELD GUIDE / {meta["id"]}</div><h1>{html.escape(meta["title"])}</h1><div class="subtitle">{html.escape(meta["subtitle"])}</div>{meta_html}</header><p class="deck">{html.escape(meta["summary"])}</p>{toc}<article>{content}</article><footer class="footer"><a href="source.md">源文档</a><a href="../../index.html">全部专题</a><span>{meta["id"]} · 2026-12-02</span></footer></div>'
  (folder/'article.html').write_text(document(meta['title'],main))
  cards=json.loads((folder/'cards.json').read_text());dest=folder/'cards';dest.mkdir(exist_ok=True)
  pages=[]
  for i,c in enumerate(cards,1):
    inner=f'<main class="card"><span class="number">{i:02}/{len(cards):02}</span><div class="eyebrow">需求工程 · {meta["id"]} / 专题摘要</div><h1>{html.escape(c["title"])}</h1><div class="summary-body">'+''.join('<p>'+html.escape(p)+'</p>' for p in c['body'])+f'</div><p class="note">{html.escape(c["note"])}<br/>完整案例、边界与自查见《{html.escape(meta["title"])}》 · v{meta["version"]}</p></main>'
    name=f'summary-{i:02}.html';(dest/name).write_text(document(c['title'],inner,True));pages.append({'html':'cards/'+name,'png':'cards/'+name.replace('.html','.png'),'purpose':'summary'})
  if plan.get('full_images'):
    parts=re.split(r'(?=<h2 id="part-)',content)
    for i,part in enumerate(parts,1):
      part=part.replace('<details>','<details open>')
      part=re.sub(r'href="([^"]+)"',lambda match:'href="'+('' if re.match(r'^(https?:|#|data:)',match.group(1)) else '../')+match.group(1)+'"',part)
      inner=f'<main class="card"><div class="eyebrow">完整图文 · {meta["id"]} / {i:02}—{len(parts):02}</div>'+('<h1>'+html.escape(meta['title'])+'</h1>' if i==1 else '')+f'<article>{part}</article><p class="note">教学模拟与候选推演 · {meta["id"]} v{meta["version"]} · 第 {i}/{len(parts)} 页</p></main>'
      name=f'full-{i:02}.html';(dest/name).write_text(document(meta['title'],inner,True));pages.append({'html':'cards/'+name,'png':'cards/'+name.replace('.html','.png'),'purpose':'full'})
  channel_copy(meta,body,cards,folder)
  hashes={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [folder/'source.md',folder/'diagrams.json',folder/'cards.json']}
  build_hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'tools/build.py',ROOT/'tools/markdown.mjs',ROOT/'tools/style.css',ROOT/'topics.json',ROOT/'modules.json']}
  groups=[]
  for purpose,label in [('full','完整专题，按页顺序阅读'),('summary','专题摘要，不能代替完整推导')]:
    selected=[page for page in pages if page['purpose']==purpose]
    if selected:
      groups.append('<section><h2>'+label+'</h2>'+''.join('<figure><img style="width:100%;height:auto" src="'+page['png']+'" alt="'+meta['id']+' '+label+' '+str(i)+'" loading="lazy"><figcaption>'+str(i)+' / '+str(len(selected))+' · <a href="'+page['png']+'">打开图片</a></figcaption></figure>' for i,page in enumerate(selected,1))+'</section>')
  gallery='<div class="frame"><nav class="top"><a href="article.html">完整图文阅读页</a><a href="../../index.html">工作问题导航</a></nav><h1>'+html.escape(meta['title'])+'</h1><p>'+meta['id']+' v'+str(meta['version'])+' · 教学模拟与候选推演。图片为独立排版，各页按语义分段。</p>'+''.join(groups)+'</div>'
  (folder/'images.html').write_text(document(meta['title']+' · 图片',gallery))
  outputs=[folder/'article.html',folder/'images.html',*assets.glob('*.svg'),*(folder/'channels').glob('*.md'),*dest.glob('*.html')]
  artifact_hashes={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in outputs}
  (folder/'delivery.json').write_text(json.dumps({'id':meta['id'],'version':str(meta['version']),'edition':EDITION,'source_hashes':hashes,'build_hashes':build_hashes,'artifact_hashes':artifact_hashes,'reading':'article.html','images':'images.html','card_pages':pages,'published':False,'reader_validated':False},ensure_ascii=False,indent=2)+'\n')
  return meta

def build_index(plans,ready):
  modules=json.loads((ROOT/'modules.json').read_text())
  items=[]
  for p in plans:
    m=ready.get(p['id'],p);link=f'topics/{p["id"]}/article.html'
    title=html.escape(m['title']);heading=f'<a href="{link}">{title}</a>' if p['id'] in ready else title
    status='已规划 · 尚未交付'
    if p['id'] in ready:
      status='图文稿已生成 · 检查记录见交付说明'
      folder=ROOT/'topics'/p['id'];record_path=folder/'browser-check.json'
      if record_path.exists():
        record=json.loads(record_path.read_text())
        if record.get('article_sha256')==hashlib.sha256((folder/'article.html').read_bytes()).hexdigest() and {v['width'] for v in record.get('viewports',[])}=={390,1280} and all(v.get('answer_toggle') and v.get('toc') and not v.get('overflow') for v in record['viewports']):
          status='阅读检查通过 · 待实际发布与读者反馈'
    link_topics=lambda ids:' · '.join(f'<a href="topics/{topic}/article.html">{topic}</a>' for topic in ids)
    reading='<p>可独立阅读。'+('需要背景时先看：'+link_topics(p.get('background',[]))+'。' if p.get('background') else '无需预读其他专题。')+'继续处理：'+link_topics(p.get('continue',[]))+'。</p>'
    items.append(f'<section class="topic" id="{p["id"]}"><div class="eyebrow">{p["id"]}</div><h2>{heading}</h2><p>{html.escape(m.get("question",m.get("summary","")))}</p>{reading}<span class="status '+('' if p['id'] in ready else 'planned')+'">'+status+'</span></section>')
  mod_html=''.join('<div><strong>'+html.escape(m['id']+' '+m['title'])+'</strong><br/>'+ ' · '.join(f'<a href="#{t}">{t}</a>' for t in m['topics'])+'</div>' for m in modules)
  main='<div class="frame"><nav class="top"><a href="../README.md">需求工程</a><a href="#modules">十模块索引</a></nav><header><div class="eyebrow">REQUIREMENTS / FIELD GUIDE</div><h1>把需求工作<br/>做得有依据。</h1><p class="subtitle">面向有经验的产品与业务人员。带着工作问题来，沿完整案例找方法、看取舍，再改一份自己的材料。</p></header><p class="deck">先看眼前的问题，或从体系索引补充。案例为教学模拟，完整项目选做；没有视频与固定课时要求。</p><div class="topic-list">'+''.join(items)+'</div><section id="modules"><h2>按知识位置查找</h2><div class="module-index">'+mod_html+'</div></section><footer class="footer">源稿与图表统一维护。实际平台发布、真实读者反馈单独记录。<br/><a href="README.md">使用与维护</a><a href="全量验收记录.md">交付与未决事项</a><a href="../course-map.html">课程概览</a></footer></div>'
  (ROOT/'index.html').write_text(document('需求工程图文实战指南',main))

def main():
  plans=json.loads((ROOT/'topics.json').read_text());ready={}
  for p in plans:
    if (ROOT/'topics'/p['id']/'source.md').exists():ready[p['id']]=build_topic(p)
  build_index(plans,ready)
  versions={}
  for topic in ready:
    folder=ROOT/'topics'/topic;manifest=json.loads((folder/'delivery.json').read_text())
    versions[topic]={'article_sha256':hashlib.sha256((folder/'article.html').read_bytes()).hexdigest(),
                     'cards':[{'file':c['png'],'html':c['html'],'html_sha256':hashlib.sha256((folder/c['html']).read_bytes()).hexdigest(),'png_sha256':hashlib.sha256((folder/c['png']).read_bytes()).hexdigest() if (folder/c['png']).exists() else None} for c in manifest['card_pages']]}
  versions['_entrypoints']={'index_sha256':hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest(),'course_map_sha256':hashlib.sha256((ROOT.parent/'course-map.html').read_bytes()).hexdigest()}
  (ROOT/'tools/preview-versions.json').write_text(json.dumps(versions,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({'built':list(ready),'planned':len(plans)},ensure_ascii=False))

if __name__=='__main__':main()
