import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {load} from 'cheerio';
import {historyCourse} from './history.mjs';

const website = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
function option(name, fallback) {
  const index = args.indexOf(name);
  if (index === -1) return fallback;
  if (!args[index + 1] || args[index + 1].startsWith('--')) throw Error('Missing value: ' + name);
  return args[index + 1];
}
const root = path.resolve(option('--root', path.join(website, '..')));
const output = path.resolve(option('--output', path.join(website, '.generated')));
if ([root, website].some(protectedDir => protectedDir === output || protectedDir.startsWith(output + path.sep))) {
  throw Error('Generated output must not replace a source directory');
}
const baseUrl = option('--base-url', process.env.READING_BASE_URL || '/requirement_better/');
if (!/^\/(?:[^?#]*\/)?$/.test(baseUrl) || baseUrl.includes('..')) throw Error('Invalid site base URL');
const guide = '12_图文实战指南';
const repoUrl = 'https://github.com/Murphy456/requirement_better';
const readJson = rel => JSON.parse(fs.readFileSync(source(rel), 'utf8'));
function source(rel) {
  const result = path.resolve(root, rel);
  if (!result.startsWith(root + path.sep)) throw Error('Content path escapes repository: ' + rel);
  if (!fs.existsSync(result) || !fs.statSync(result).isFile()) throw Error('Missing content: ' + rel);
  return result;
}
const href = rel => baseUrl + rel.split('/').map(encodeURIComponent).join('/');
const blobHref = rel => repoUrl + '/blob/main/' + rel.split('/').map(encodeURIComponent).join('/');
const plans = readJson(guide + '/topics.json');
const stages = new Set(['明确问题', '调查分析', '方案与规格', '验证交付', '持续改进', '全程适用']);
const modules = readJson(guide + '/modules.json');
const config = readJson('website/catalog.json');
if (Object.hasOwn(config, 'enabledTopics')) throw Error('enabledTopics is not a publication filter; register prepared topics only');
const unique = (items, label) => {
  const ids = items.map(x => x.id);
  if (new Set(ids).size !== ids.length) throw Error('Duplicate ' + label + ' ID');
  if (ids.some(id => !/^[A-Z][A-Za-z0-9-]*$/.test(id))) throw Error('Invalid ' + label + ' ID');
};
unique(plans, 'topic');
unique(modules, 'category');
const topicIds = new Set(plans.map(x => x.id));
const categoryIds = new Set(modules.map(x => x.id));
for (const module of modules) {
  for (const id of module.topics) if (!topicIds.has(id)) throw Error('Unknown topic ' + id + ' in ' + module.id);
}
for (const id of Object.keys(config.categoryLabels || {})) {
  if (!categoryIds.has(id)) throw Error('Unknown category label: ' + id);
}
for (const [id, category] of Object.entries(config.primaryCategories || {})) {
  if (!topicIds.has(id) || !categoryIds.has(category)) throw Error('Invalid primary category: ' + id);
}
const categories = modules.map(module => ({
  id: module.id,
  title: config.categoryLabels?.[module.id]?.title || module.title,
  description: config.categoryLabels?.[module.id]?.description || '查看' + module.title + '相关的专题与材料。',
}));
const published = new Set([guide + '/index.html', 'course-map.html']);
const topics = plans.map(plan => {
  if (!plan.title?.trim() || !plan.question?.trim()) throw Error('Missing title or question: ' + plan.id);
  if (!stages.has(plan.stage)) throw Error('Unknown work stage: ' + plan.id);
  for (const id of [...(plan.background || []), ...(plan.continue || [])]) {
    if (!topicIds.has(id)) throw Error('Unknown related topic: ' + id);
  }
  const memberships = modules.filter(m => m.topics.includes(plan.id)).map(m => m.id);
  const primary = config.primaryCategories?.[plan.id] || (memberships.length === 1 ? memberships[0] : null);
  if (!primary || !memberships.includes(primary)) throw Error('One main category required: ' + plan.id);
  const folder = guide + '/topics/' + plan.id;
  const delivery = readJson(folder + '/delivery.json');
  const article = folder + '/article.html';
  const $ = load(fs.readFileSync(source(article), 'utf8'));
  const headings = $('article h2[id]').toArray().map(el => ({id: $(el).attr('id'), title: $(el).text()}));
  published.add(article);
  published.add(folder + '/images.html');
  const assetsDir = path.join(root, folder, 'assets');
  for (const name of fs.readdirSync(assetsDir)) {
    if (name.endsWith('.svg')) published.add(folder + '/assets/' + name);
  }
  const cards = delivery.card_pages.map(card => {
    if (!['summary', 'full'].includes(card.purpose)) throw Error('Unknown card format: ' + plan.id);
    published.add(folder + '/' + card.html);
    published.add(folder + '/' + card.png);
    return {purpose: card.purpose, url: href(folder + '/' + card.png), file: card.png};
  });
  return {
    id: plan.id, title: plan.title, question: plan.question, stage: plan.stage,
    summary: $('.deck').first().text(), primary,
    relatedCategories: memberships.filter(id => id !== primary),
    background: plan.background || [], continue: plan.continue || [],
    article: href(article), images: href(folder + '/images.html'),
    headings, cards,
  };
});
const templates = (config.templates || []).map(template => {
  for (const id of template.categories) if (!categoryIds.has(id)) throw Error('Unknown template category: ' + id);
  const raw = fs.readFileSync(source(template.file), 'utf8');
  const title = raw.match(/^#\s+(.+)$/m)?.[1];
  if (!title) throw Error('Template title missing: ' + template.file);
  published.add(template.file);
  return {title, categories: template.categories, url: href(template.file), file: path.basename(template.file)};
});
const history = historyCourse({root, config, baseUrl});
for (const file of history.documents.keys()) published.add(file);
fs.rmSync(output, {recursive: true, force: true});
const staticDir = path.join(output, 'static');
fs.mkdirSync(staticDir, {recursive: true});
const rewrittenReferences = [];
for (const rel of [...published].sort()) {
  const dest = path.join(staticDir, rel);
  fs.mkdirSync(path.dirname(dest), {recursive: true});
  if (history.documents.has(rel)) {
    fs.writeFileSync(dest, history.render(rel));
    continue;
  }
  const original = fs.readFileSync(source(rel));
  if (!rel.endsWith('.html')) {
    fs.writeFileSync(dest, original);
    continue;
  }
  const $ = load(original.toString('utf8'));
  if (rel === guide + '/index.html') {
    $('head').append($('<meta http-equiv="refresh">').attr('content', '0;url=' + baseUrl));
  }
  $('[href], [src]').each((_, el) => {
    for (const attr of ['href', 'src']) {
      const ref = $(el).attr(attr);
      if (!ref || /^(?:[a-z]+:|\/\/|#)/i.test(ref)) continue;
      const parsed = new URL(ref, 'https://reading.invalid/' + rel);
      const target = decodeURIComponent(parsed.pathname).replace(/^\//, '');
      const suffix = parsed.search + parsed.hash;
      if (target === 'README.md') {
        $(el).attr(attr, baseUrl + suffix);
      } else if (history.sourceRoutes.has(target)) {
        $(el).attr(attr, href(history.sourceRoutes.get(target)) + suffix);
      } else if (published.has(target)) {
        const navigation = target === guide + '/index.html';
        const destinationTopic = navigation && topics.find(t => '#' + t.id === parsed.hash);
        $(el).attr(attr, destinationTopic ? destinationTopic.article : navigation ? baseUrl + suffix : href(target) + suffix);
      } else {
        source(target);
        if (attr === 'src') throw Error('Asset outside publishing list: ' + target);
        $(el).attr(attr, blobHref(target) + suffix);
        rewrittenReferences.push({from: rel, to: target});
      }
    }
  });
  const topic = topics.find(t => rel === guide + '/topics/' + t.id + '/article.html');
  const nav = $('<nav class="reading-site-nav" aria-label="阅读站导航"></nav>');
  nav.append($('<a>阅读首页</a>').attr('href', baseUrl));
  nav.append($('<a>实战指南</a>').attr('href', baseUrl + '#modules'));
  nav.append($('<a>系统课程</a>').attr('href', baseUrl + 'course/'));
  if (topic) {
    const category = categories.find(c => c.id === topic.primary);
    nav.append($('<a></a>').text(category.title).attr('href', baseUrl + 'categories/' + category.id + '/'));
    $('.frame > nav.top').remove();
    const related = $('<aside class="reading-materials" aria-label="配套资料"><h2>配套资料与延伸阅读</h2></aside>');
    for (const template of templates.filter(t => t.categories.includes(topic.primary))) {
      related.append($('<p></p>').append($('<a></a>').text(template.title + '（Markdown）').attr('href', template.url).attr('download', template.file)));
    }
    related.append($('<p></p>').append($('<a>查看本文配套图片</a>').attr('href', topic.images)));
    const ids = [...new Set([...topic.background, ...topic.continue])];
    for (const id of ids) {
      const next = topics.find(t => t.id === id);
      related.append($('<p></p>').append($('<a></a>').text(next.title).attr('href', next.article)));
    }
    $('article').after(related);
  }
  $('body').prepend(nav);
  $('head').append($('<link rel="stylesheet">').attr('href', baseUrl + 'reader.css'));
  fs.writeFileSync(dest, $.html());
}
let sourceCommit = process.env.GITHUB_SHA;
if (!sourceCommit) {
  try { sourceCommit = execFileSync('git', ['rev-parse', 'HEAD'], {cwd: root, encoding: 'utf8'}).trim(); }
  catch { sourceCommit = 'local'; }
}
const taskIndex = fs.readFileSync(source('08_项目维护/课程改版/公开内容可读性优化/任务索引.md'), 'utf8');
const progress = taskIndex.split('\n').filter(line => /^\| T\d+ \|/.test(line)).map(line => {
  const cells = line.split('|').slice(1, -1).map(x => x.trim());
  const match = cells[1].match(/^\[#(\d+)\]\(([^)]+)\)\s+(.+)$/);
  if (!match || !cells[3]) throw Error('Invalid task status row: ' + cells[0]);
  return {id: cells[0], issue: Number(match[1]), url: match[2], title: match[3], status: cells[3]};
});
if (!progress.length) throw Error('Task status index is empty');
const catalog = {baseUrl, repoUrl, categories, topics, templates, progress, history: history.catalog};
catalog.routes = [
  {route: '', kind: 'home'},
  {route: 'categories/', kind: 'categories'},
  {route: 'topics/', kind: 'topics'},
  {route: 'resources/', kind: 'resources'},
  {route: 'overview/', kind: 'overview'},
  {route: 'course/', kind: 'course'},
  {route: 'course/materials/', kind: 'course-materials'},
  {route: 'course/revisions/', kind: 'course-revisions'},
  ...categories.filter(c => catalog.topics.some(t => t.primary === c.id || t.relatedCategories.includes(c.id)))
    .map(c => ({route: 'categories/' + c.id + '/', kind: 'category', id: c.id})),
  ...catalog.topics.map(t => ({route: 'topics/' + t.id + '/', kind: 'topic', id: t.id})),
];
const manifest = [...published].sort().map(file => ({
  file,
  source: history.sourceFor ? history.sourceFor(file) : file,
  sourceSha256: crypto.createHash('sha256').update(fs.readFileSync(source(history.sourceFor ? history.sourceFor(file) : file))).digest('hex'),
}));
fs.writeFileSync(path.join(output, 'catalog.json'), JSON.stringify(catalog, null, 2) + '\n');
fs.writeFileSync(path.join(output, 'publish-manifest.json'), JSON.stringify({files: manifest, rewrittenReferences}, null, 2) + '\n');
fs.writeFileSync(path.join(staticDir, 'build-info.json'), JSON.stringify({sourceCommit, topicIds: catalog.topics.map(t => t.id),courseLessonIds: catalog.history.lessons.filter(l=>l.version==='baseline').map(l=>l.id)}) + '\n');
console.log(JSON.stringify({topics: catalog.topics.map(t => t.id), categories: categories.length, publishedFiles: published.size}));
