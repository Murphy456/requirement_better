import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {load} from 'cheerio';
const {marked} = await import(new URL('../../12_图文实战指南/node_modules/marked/lib/marked.esm.js', import.meta.url));

const esc = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const hash = value => crypto.createHash('sha256').update(value).digest('hex');
const encode = rel => rel.split('/').map(encodeURIComponent).join('/');
const slug = value => value.toLowerCase().replace(/[^\p{L}\p{N}\p{M}_\-\s]/gu,'').replaceAll(' ','-');
const styles = fs.readFileSync(new URL('history.css', import.meta.url),'utf8');
const controls = fs.readFileSync(new URL('history-controls.js', import.meta.url),'utf8');
const stages = ['明确问题','明确问题','调查分析','调查分析','方案与规格','方案与规格','验证交付','验证交付','持续改进','持续改进'];
const labels = {'00_课程设计':'课程设计','01_知识体系':'核心知识','02_课程模块':'教学设计','03_贯穿案例':'案例材料','04_练习与评价':'练习与自查','05_工作模板':'工作底稿','06_AI辅助':'AI 协作','07_参考资料':'术语与参考','09_样课':'样课说明','讲师备课':'公开备课题'};

function flowDiagram(text) {
  const nodes=new Map([...text.matchAll(/([A-Z])(?:\["([^"]+)"\]|\{"([^"]+)"\})/g)].map(m=>[m[1],m[2]||m[3]]));
  const points={A:[300,45],B:[300,155],C:[300,265],D:[300,375],F:[300,485],E:[150,620],G:[450,620]};
  if([...nodes.keys()].sort().join('')!=='ABCDEFG')throw Error('Unsupported historical workflow nodes');
  const edges=[...text.matchAll(/^\s*([A-Z])(?:\["[^"]+"\]|\{"[^"]+"\})?\s*-->(?:\|"([^"]+)"\|)?\s*([A-Z])/gm)].map(([,from,label,to])=>({from,label:label||'',to}));
  let svg='<svg viewBox="0 0 600 700" role="img" aria-label="经办取得快照、核实缺号和比对台账的流程"><defs><marker id="flow-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8" fill="#346653"/></marker></defs>';
  for(const edge of edges){
    const [x,y]=points[edge.from],[a,b]=points[edge.to];
    const d=edge.from==='C'&&edge.to==='E'?`M${x-115} ${y+30}H20V${b+30}H${a-117}`:`M${x} ${y+62}L${a} ${b-3}`;
    svg+=`<path d="${d}" stroke="#346653" stroke-width="2" fill="none" marker-end="url(#flow-arrow)"/>`;
    if(edge.label)svg+=`<text x="${edge.from==='C'&&edge.to==='E'?40:(x+a)/2+12}" y="${edge.from==='C'&&edge.to==='E'?y+100:(y+62+b)/2}" font-size="18" fill="#345544">${esc(edge.label)}</text>`;
  }
  for(const [key,label] of nodes){
    const [x,y]=points[key],lines=label.match(/.{1,10}/gu);
    svg+=`<rect x="${x-115}" y="${y}" width="230" height="62" rx="${['C','F'].includes(key)?28:9}" fill="#edf4ee" stroke="#8caf9c"/>`;
    svg+=`<text x="${x}" y="${y+(lines.length===1?39:26)}" text-anchor="middle" font-size="20" fill="#203c30">${lines.map((line,i)=>`<tspan x="${x}" dy="${i?25:0}">${esc(line)}</tspan>`).join('')}</text>`;
  }
  return '<figure class="history-diagram">'+svg+'</svg><figcaption>快照导出之后，缺号仍需核实；待确认项保留可见。</figcaption></figure><ul>'+edges.map(e=>`<li>${esc(nodes.get(e.from))} → ${esc(nodes.get(e.to))}${e.label?'（'+esc(e.label)+'）':''}</li>`).join('')+'</ul>';
}

function stateDiagram(text) {
  if(text.trim().startsWith('flowchart TD'))return flowDiagram(text);
  if (!text.trim().startsWith('stateDiagram-v2')) throw Error('Unsupported historical diagram');
  const edges = [...text.matchAll(/^\s*(\S+)\s*-->\s*([^:\s]+)(?::\s*(.+))?$/gm)]
    .map(([,from,to,label])=>({from,to,label:label||''}));
  const nodes = [...new Set(edges.flatMap(e=>[e.from,e.to]))].filter(n=>n!=='[*]');
  if (!nodes.length) throw Error('Empty historical state diagram');
  const y = node => 35 + nodes.indexOf(node)*110;
  const height = nodes.length*110+30;
  let svg = `<svg viewBox="0 0 600 ${height}" role="img" aria-label="工单状态及主管确认、退回和重开关系"><defs><marker id="state-arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8" fill="#346653"/></marker></defs>`;
  for (const [i,node] of nodes.entries()) svg+=`<rect x="185" y="${y(node)}" width="230" height="58" rx="10" fill="#edf4ee" stroke="#8caf9c"/><text x="300" y="${y(node)+37}" text-anchor="middle" font-size="24" fill="#203c30">${esc(node)}</text>`;
  for (const edge of edges.filter(e=>e.from!=='[*]')) {
    const forward=nodes.indexOf(edge.to)>nodes.indexOf(edge.from);
    const a=y(edge.from)+29,b=y(edge.to)+29;
    svg+=forward?`<path d="M300 ${a+29}V${b-31}" stroke="#346653" fill="none" stroke-width="2" marker-end="url(#state-arrow)"/>`:
      `<path d="M415 ${a}H${edge.from==='已关闭'?560:505}V${b}H417" stroke="#346653" fill="none" stroke-width="2" marker-end="url(#state-arrow)"/>`;
  }
  svg+='</svg>';
  return `<figure class="history-diagram">${svg}<figcaption>状态由事件推动；下方列出每条转换。</figcaption></figure><ul class="state-transitions">${edges.map(e=>`<li>${esc(e.from==='[*]'?'起点':e.from)} → ${esc(e.to)}${e.label?'：'+esc(e.label):''}</li>`).join('')}</ul>`;
}

function markdown(raw) {
  const text=raw.startsWith('---\n')?raw.slice(raw.indexOf('\n---',4)+4):raw;
  const $=load('<article>'+marked.parse(text,{gfm:true})+'</article>');
  const used=new Map();
  $('h1,h2,h3,h4,h5,h6').each((_,el)=>{
    const key=slug($(el).text());const n=used.get(key)||0;used.set(key,n+1);
    $(el).attr('id',key+(n?'-'+n:''));
  });
  $('pre > code.language-mermaid').each((_,el)=>$(el).parent().replaceWith(stateDiagram($(el).text())));
  $('table').wrap('<div class="table-wrap" tabindex="0" role="region" aria-label="表格，可左右滚动"></div>');
  return $;
}

export function historyCourse({root, config, baseUrl}) {
  const registration=config.history;
  if (!registration) return {catalog:{lessons:[],resources:[]}, documents:new Map(), sourceRoutes:new Map()};
  const documents=new Map(),sourceRoutes=new Map(),entries=new Map();
  const read = rel => {
    const file=path.resolve(root,rel);
    if (!file.startsWith(root+path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) throw Error('Missing history source: '+rel);
    return fs.readFileSync(file,'utf8');
  };
  for (const rel of registration.sources) {
    if (entries.has(rel)) throw Error('Duplicate history source: '+rel);
    const raw=read(rel),version=rel.startsWith('11_')?'candidate':'baseline';
    const id=raw.match(/^id: (L\d\d\.\d\d)$/m)?.[1];
    const title=raw.match(/^# (.+)$/m)?.[1];
    if (!title) throw Error('History title missing: '+rel);
    const module=id?'M'+id.slice(1,3):rel.match(/(?:^|\/)(?:[KMCA])?(\d\d)_/)?.[1];
    const file=id?`course/${version==='candidate'?'revisions':'lessons'}/${id}/index.html`:rel.replace(/\.md$/,'.html');
    const role=id?'课程讲解':Object.entries(labels).find(([dir])=>rel.split('/').includes(dir))?.[1]||'版本说明';
    const stage=id==='L10.02'?'全程适用':id?stages[Number(id.slice(1,3))-1]:'全程适用';
    const entry={source:rel,file,title,version,role,id,module,stage,raw,sha256:hash(raw),url:baseUrl+encode(file.replace(/index.html$/,''))};
    entries.set(rel,entry);documents.set(file,entry);sourceRoutes.set(rel,file);
  }
  const lessons=[...entries.values()].filter(e=>e.id).sort((a,b)=>a.id.localeCompare(b.id));
  for (const version of ['baseline','candidate']) {
    const ids=lessons.filter(e=>e.version===version).map(e=>e.id);
    if (ids.length!==30 || new Set(ids).size!==30) throw Error('Thirty unique historical lessons required: '+version);
  }
  for (const legacy of registration.legacyHtml) {
    read(legacy.file);
    const entry=legacy.lesson?lessons.find(e=>e.id===legacy.lesson && e.version===legacy.version):null;
    if (legacy.lesson && !entry) throw Error('Unknown legacy lesson: '+legacy.file);
    documents.set(legacy.file,{...entry,legacy:true,file:legacy.file,version:legacy.version,demo:!entry});
  }
  const url = rel => baseUrl+encode(rel);
  const repoUrl='https://github.com/Murphy456/requirement_better';
  function links($, entry, offline=false) {
    $('[href],[src]').each((_,el)=>{
      for (const attr of ['href','src']) {
        const ref=$(el).attr(attr);
        if (!ref || /^(?:[a-z]+:|\/\/|#)/i.test(ref)) continue;
        const parsed=new URL(ref,'https://history.invalid/'+entry.source);
        const target=decodeURIComponent(parsed.pathname).replace(/^\//,'');
        if (!fs.existsSync(path.join(root,target)) && !documents.has(target)) throw Error(entry.source+': missing history link '+ref);
        const suffix=parsed.search+parsed.hash;
        if (offline) {
          const lesson=entries.get(target);
          const legacy=lesson?.id && registration.legacyHtml.find(e=>e.lesson===lesson.id && e.version===lesson.version);
          $(el).attr(attr,encode(path.posix.relative(path.posix.dirname(entry.file),legacy?.file||target))+suffix);
        } else {
          const destination=sourceRoutes.get(target)|| (documents.has(target)?target:null);
          $(el).attr(attr,target==='README.md'?baseUrl+suffix:destination?url(destination)+suffix:repoUrl+'/blob/main/'+encode(target)+suffix);
        }
      }
    });
  }
  const caseCache=new Map();
  function caseDocument(rel) {
    if (!caseCache.has(rel))caseCache.set(rel,markdown(read(rel)));
    return caseCache.get(rel);
  }
  function materialHeading($,anchor) {
    const paragraph=anchor.closest('p');
    const heading=(paragraph.length?paragraph:anchor).nextAll('h2').first();
    if(!heading.length)throw Error('Material heading missing after '+anchor.attr('id'));
    return heading;
  }
  function materialExcerpt(entry) {
    if (!entry.id)return '';
    const prefix=entry.version==='candidate'?'11_文稿优化候选版_v1.1/课程知识库/':'';
    const main=entry.raw.split('## 选做：换成招聘初筛场景')[0];
    const recruitment=entry.version==='candidate'||['L01.01','L03.02','L07.01'].includes(entry.id);
    if (entry.id==='L10.02') {
      const rel=prefix+'04_练习与评价/03_诊断与结课任务.md';const $=caseDocument(rel);
      const anchor=$('a[id^="公开迁移练习"]').first();
      const h=materialHeading($,anchor);
      const frag=load('<div>'+h.nextUntil('h2').not('a[id]').toArray().map(e=>$.html(e)).join('')+'</div>');
      links(frag,{...entry,source:rel});
      return '<section class="lesson-materials"><h2 id="lesson-materials">本课用到的材料</h2>'+frag('div').first().html()+'</section>';
    }
    const rel=prefix+'03_贯穿案例/'+(recruitment?'招聘助手/01_模拟材料.md':'01_原始材料.md');
    const $=caseDocument(rel);
    const names=recruitment?['招聘专员的访谈摘录','一次初筛观察记录','招聘授权与使用规则','用人经理的要求','五行初筛记录','岗位说明更新后的复核记录','简历辅助比对候选要求','整批简历处理的性能候选要求']:
      ['财务经办的访谈摘录','一次工单核对观察','园区授权规则','维修班组的说明','五行工单记录','跨期重开的工单记录'];
    const ids=recruitment?['r-e01','r-e02','r-e03','r-e04','r-e05','r-e06','r-req01','r-q01']:['e01','e02','e03','e04','e05','e06'];
    const blocks=[];
    for (let i=0;i<names.length;i++) {
      if (!main.includes(names[i]))continue;
      const anchor=$('a[id^="'+ids[i]+'-"]').first();
      if (!anchor.length)throw Error('Case material anchor missing: '+rel+' '+ids[i]);
      const h=materialHeading($,anchor);
      blocks.push('<h3>'+esc(names[i])+'</h3>'+h.nextUntil('h2').not('a[id]').toArray().map(e=>$.html(e)).join(''));
    }
    if (!recruitment) {
      for (const [name,relPath] of [['规则','03_贯穿案例/02_分析与建模参考.md'],['要求','03_贯穿案例/03_需求规格与验收参考.md']]) {
        const other=caseDocument(prefix+relPath);
        other('table').each((_,table)=>{
          const rows=[];
          other(table).find('tbody tr').each((_,tr)=>{
            const first=other(tr).children('td').first().text();
            if(first && main.includes(first))rows.push(other.html(tr));
          });
          if(rows.length){
            const title=other(table).closest('.table-wrap').prevAll('h2').first().text()||name;
            blocks.push('<h3>本课引用的'+esc(title)+'</h3><div class="table-wrap" tabindex="0"><table><thead>'+other(table).find('thead').html()+'</thead><tbody>'+rows.join('')+'</tbody></table></div>');
          }
        });
        const candidates=other('li').filter((_,li)=>{
          const name=other(li).text().split('：')[0];
          return ['导出耗时的候选要求','导出范围与字段的保护要求','操作记录与保留期限要求'].includes(name)&&main.includes(name);
        });
        if(candidates.length)blocks.push('<h3>本课引用的候选质量与运行要求</h3><p>以下仍是教学候选，实际环境、目标与保留期限须由相关角色确认。</p><ul>'+candidates.toArray().map(li=>other.html(li)).join('')+'</ul>');
      }
    }
    if(!blocks.length){
      const anchor=$('a[id^="'+(recruitment?'r-e03':'e03')+'-"]').first();
      const h=materialHeading($,anchor);
      blocks.push('<h3>'+(recruitment?'招聘授权与使用规则':'园区授权规则')+'</h3>'+h.nextUntil('h2').not('a[id]').toArray().map(e=>$.html(e)).join(''));
    }
    const frag=load('<div>'+blocks.join('')+'</div>');frag('[id]').removeAttr('id');links(frag,{...entry,source:rel});
    return '<section class="lesson-materials"><h2 id="lesson-materials">本课用到的材料</h2>'+frag('div').first().html()+'</section>';
  }
  function body(entry, offline) {
    const $=markdown(entry.raw);$('h1').first().remove();links($,entry,offline);
    if(entry.id) {
      const first=$('article > h2').first();
      first.prevAll('p').each((_,el)=>{
        if (/^(?:准备|课前|请学员|授课时|投屏与作答)/.test($(el).text()))$(el).wrap('<details class="teaching-note"><summary>备课资料与授课安排</summary></details>');
      });
      $('p').each((_,el)=>{
        const text=$(el).text().trim();
        if (/^（[\s\S]*）$/.test(text) || /^讲师提示/.test(text))$(el).wrap('<details class="teaching-note"><summary>授课组织提示</summary></details>');
      });
      $('article > h2').each((_,h)=>{
        const content=$(h).text();const time=content.match(/^(\d\d:\d\d[–—-]\d\d:\d\d)\s*/)?.[1]||'';
        if(time)$(h).text(content.replace(/^\d\d:\d\d[–—-]\d\d:\d\d\s*/,''));
        const children=$(h).nextUntil('h2');
        $(h).add(children).wrapAll('<section class="lesson-section" tabindex="-1" data-time="'+esc(time)+'"></section>');
      });
      const alt=$('section').filter((_,el)=>$(el).children('h2').text().startsWith('选做：换成招聘'));
      if(alt.length)alt.wrap('<details class="alternate-case"><summary>选做：用招聘初筛再试一次</summary></details>');
    }
    return $('article').html();
  }
  function related(entry,offline) {
    if(!entry.id)return '';
    const prefix=entry.version==='candidate'?'11_文稿优化候选版_v1.1/课程知识库/':'';
    const number=entry.id.slice(1,3);
    const materials=[...entries.values()].filter(e=>e.version===entry.version && !e.id && (
      e.source.includes('/M'+number+'_')||e.source.includes('/K'+number+'_')||e.source.includes('/A'+number+'_')||
      e.source.endsWith('04_练习与评价/02_评分量规.md')));
    const alt=lessons.find(e=>e.id===entry.id && e.version!==entry.version);
    return '<aside class="reading-materials"><h2>配套资料与版本参考</h2>'+materials.map(e=>`<p><a href="${esc(offline?encode(path.posix.relative(path.posix.dirname(entry.file),e.source)):e.url)}">${esc(e.title)} · ${esc(e.role)}</a></p>`).join('')+
      (offline?'':`<p><a href="${esc(alt.url)}">${entry.version==='candidate'?'完整讲解':'候选讲稿（修订参考）'}：${esc(entry.title)}</a></p>`)+
      `<p><a href="${repoUrl}/blob/main/${encode(entry.source)}">查看 Markdown 源文件</a></p></aside>`;
  }
  function render(file,{offline=false}={}) {
    const entry=documents.get(file);
    if(!entry)throw Error('Unregistered history page '+file);
    if(entry.demo) {
      const picks=lessons.filter(e=>e.version===entry.version && ['L01.01','L03.02','L07.01'].includes(e.id));
      return shell(entry,'三节样课阅读与投屏', '<h2>按当前讲稿阅读</h2><p>旧展示入口继续可用。每课默认显示全文，可按需进入分段投屏。</p>'+picks.map(e=>`<p><a href="${esc(offline?encode(path.posix.relative(path.posix.dirname(entry.file),registration.legacyHtml.find(x=>x.version===e.version&&x.lesson===e.id).file)):e.url)}">${esc(e.title)}</a></p>`).join(''),'',offline);
    }
    const html=body(entry,offline);
    const $=load('<article>'+html+'</article>');
    const toc=$('h2[id]').toArray().map(el=>`<li><a href="#${esc($(el).attr('id'))}">${esc($(el).text())}</a></li>`).join('');
    const contents=toc?`<details class="toc"><summary>本页目录</summary><ol>${toc}</ol></details>`:'';
    return shell(entry,entry.title,contents+(!offline?materialExcerpt(entry):'')+'<article>'+html+'</article>'+related(entry,offline),entry.id?'<div class="presentation-tools"><button id="presentation-toggle" aria-pressed="false">分段投屏</button><div id="slide-navigation" hidden><button id="previous" aria-label="上一段">上一段</button><span id="page-count" aria-live="polite"></span><button id="next" aria-label="下一段">下一段</button></div><span class="muted">默认全文阅读；讲师提示可按需展开。</span></div>':'',offline);
  }
  function shell(entry,title,html,toolbar,offline) {
    const nav=offline?`<a href="${encode(path.posix.relative(path.posix.dirname(entry.file),entry.version==='candidate'?'11_文稿优化候选版_v1.1/README.md':'README.md'))}">课程说明</a>`:
      `<a href="${baseUrl}">阅读首页</a><a href="${baseUrl}course/">系统课程</a><a href="${baseUrl}course/materials/">课程资料</a><a href="${baseUrl}course/revisions/">讲稿修订参考</a>`;
    return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)} · 需求工程</title><meta name="history-source" content="${esc(entry.source||'sample-index')}"><meta name="history-source-sha256" content="${entry.sha256||''}"><style>${styles}</style></head><body data-version="${entry.version}"><a class="skip" href="#reading">跳到正文</a><nav class="reading-site-nav">${nav}</nav><main class="history-frame" id="reading"><header><p class="eyebrow">${entry.version==='candidate'?'候选讲稿 · 修订参考':'需求工程 · 系统课程'}</p><h1>${esc(title)}</h1><p class="meta">${esc(entry.stage||'全程适用')} · ${esc(entry.role||'样课')} · 教学模拟</p>${entry.id?'<p class="muted">原授课预算 25 分钟；自学按需阅读，练习选做。</p>':''}</header>${toolbar}${html}</main><footer>需求工程课程 · 文稿与网页检查不代表真实读者效果</footer><script>${controls}</script></body></html>`;
  }
  const clean = ({raw,...entry})=>entry;
  return {documents,sourceRoutes,render,catalog:{lessons:lessons.map(clean),resources:[...entries.values()].filter(e=>!e.id).map(clean)},sourceFor:file=>documents.get(file)?.source||file};
}

export function regenerateLegacy(root) {
  const config=JSON.parse(fs.readFileSync(path.join(root,'website/catalog.json'),'utf8'));
  const history=historyCourse({root,config,baseUrl:'/requirement_better/'});
  const rows=[];
  for(const legacy of config.history.legacyHtml) {
    const html=history.render(legacy.file,{offline:true});fs.writeFileSync(path.join(root,legacy.file),html);
    rows.push({file:legacy.file,source:history.sourceFor(legacy.file),sha256:hash(html)});
  }
  const usageRows=[];
  for(const guide of config.history.usageGuides||[]){
    const old=fs.readFileSync(path.join(root,guide.file),'utf8');
    const title=old.match(/^# (.+)$/m)[1];
    const titleAnchor=guide.legacyAnchors[0];
    let text=(slug(title)!==titleAnchor?`<a id="${titleAnchor}"></a>\n\n`:'')+'# '+title+'\n\n';
    text+='本页按当前讲稿的授课时段生成。读者默认连续阅读；讲师可按需进入分段投屏，原预算不作为阅读限时。\n\n## 打开和分发\n\n';
    text+='1. 在线打开课文或下载 HTML。页面初始显示全文，讲师提示单独展开。\n2. 点击“分段投屏”后，用上一段、下一段或左右方向键切换；按 Escape 返回全文。需要全屏时使用浏览器菜单。\n3. 练习可选做，参考资料从课文取得。性能阈值的比较使用纸笔或白板，按讲稿保留原候选值。\n\n';
    const picks=history.catalog.lessons.filter(e=>e.version===guide.version&&['L01.01','L03.02','L07.01'].includes(e.id));
    for(const [i,lesson] of picks.entries()){
      const legacy=config.history.legacyHtml.find(e=>e.version===guide.version&&e.lesson===lesson.id);
      const rel=path.posix.relative(path.posix.dirname(guide.file),legacy.file);
      const oldAnchor=guide.legacyAnchors.find(a=>a.startsWith('s0'+(i+1)+'-'));
      if(oldAnchor)text+=`<a id="${oldAnchor}"></a>\n\n`;
      text+=`## [${lesson.title}](${rel})\n\n| 原授课时段 | 本段主题 | 讲师组织提示 |\n| --- | --- | --- |\n`;
      const raw=fs.readFileSync(path.join(root,lesson.source),'utf8');
      const slots=[...raw.matchAll(/^## (\d\d:\d\d[–—-]\d\d:\d\d)\s*([^\n]+)/gm)];
      for(const [j,slot] of slots.entries()){
        const segment=raw.slice(slot.index+slot[0].length,slots[j+1]?.index||raw.length);
        const note=segment.match(/\*讲师提示[\s\u3000]+([^*]+)\*/)?.[1]||segment.match(/（([^）]+)）/)?.[1]||'阅读本段讲解，按需选做文内练习。';
        text+=`| ${slot[1]} | ${slot[2].replaceAll('|','\\|')} | ${note.replaceAll('|','\\|').replaceAll('\n',' ')} |\n`;
      }
      text+='\n';
    }
    text=text.trimEnd()+'\n';
    fs.writeFileSync(path.join(root,guide.file),text);
    usageRows.push({file:guide.file,kind:'teaching-time-index',sourceFiles:picks.map(e=>e.source),sha256:hash(text)});
  }
  const modules=Object.entries(config.categoryLabels);
  const main=history.catalog.lessons.filter(e=>e.version==='baseline');
  const groups=modules.map(([id,category])=>`<details class="map-module" id="${id}"><summary>${esc(category.title)}</summary><ul>${main.filter(e=>e.module===id).map(e=>`<li><a id="${e.id}" href="${encode(e.source)}">${esc(e.title)}</a> <span class="meta">${esc(e.stage)}</span></li>`).join('')}</ul></details>`).join('');
  const map=`<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>需求工程课程概览</title><style>${styles}.map-module{padding:18px;background:#fff;border:1px solid #ccdcd0;border-radius:8px;margin:14px 0}.map-module li{margin:14px 0}</style></head><body><nav class="reading-site-nav"><a href="README.md">课程说明</a><a href="12_%E5%9B%BE%E6%96%87%E5%AE%9E%E6%88%98%E6%8C%87%E5%8D%97/index.html">实战指南</a><a href="#modules">三十课目录</a><a href="#status">建设记录</a></nav><main class="history-frame" id="top"><header><h1 id="course-title">需求工程课程概览</h1><p>面向有经验的产品与业务人员，把业务诉求转成有依据、可验证的需求。</p></header><section id="route"><h2 id="heading-route">按眼前工作选择入口</h2><p>实战指南围绕完整工作问题展开；下方三十课帮助系统查用方法。每课可独立阅读，练习选做。</p></section><section id="modules"><span id="dots"></span><h2 id="heading-modules">三十课与工作阶段</h2>${groups}</section><section id="status"><h2 id="heading-status">文稿、网站与学习效果分别记录</h2><p>两版本讲稿、知识、案例和练习已按用途整理。内容与网页验收见<a href="08_%E9%A1%B9%E7%9B%AE%E7%BB%B4%E6%8A%A4/%E8%AF%BE%E7%A8%8B%E6%94%B9%E7%89%88/%E5%8E%86%E5%8F%B2%E8%AF%BE%E7%A8%8B%E5%8F%AF%E8%AF%BB%E6%80%A7%E4%BC%98%E5%8C%96/spec.md">本轮规格与记录</a>及<a href="https://github.com/Murphy456/requirement_better/issues/24">发布核验</a>。</p></section><section id="todo"><h2 id="heading-todo">仍需实际取得的证据</h2><p>真实试讲、读者理解、评分校准和工作改善待实际验证。网页发布不表示已经开班或完成这些活动。</p></section><section id="details"><h2 id="heading-details">版本与配套</h2><p><a href="11_%E6%96%87%E7%A8%BF%E4%BC%98%E5%8C%96%E5%80%99%E9%80%89%E7%89%88_v1.1/README.md">候选讲稿与配套说明</a>保留修订参考用途，工单与招聘案例的规则分别核对。</p></section></main></body></html>`;
  fs.writeFileSync(path.join(root,'course-map.html'),map);
  const inputs=Object.fromEntries(config.history.sources.map(rel=>[rel,hash(fs.readFileSync(path.join(root,rel)))]));
  const record={generator:'website/scripts/history.mjs',generator_sha256:hash(fs.readFileSync(fileURLToPath(import.meta.url))),catalog_sha256:hash(fs.readFileSync(path.join(root,'website/catalog.json'))),css_sha256:hash(styles),controls_sha256:hash(controls),inputs,files:[...rows,...usageRows,{file:'course-map.html',source:'website/catalog.json',sha256:hash(map)}]};
  fs.writeFileSync(path.join(root,'08_项目维护/课程改版/历史课程可读性优化/派生成品.json'),JSON.stringify(record,null,2)+'\n');
  return rows.length;
}
