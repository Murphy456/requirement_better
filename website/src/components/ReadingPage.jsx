import React from 'react';
import Layout from '@theme/Layout';

function TopicCard({topic, catalog}) {
  const category = catalog.categories.find(c => c.id === topic.primary);
  return <a className="reading-card topic-card" href={catalog.baseUrl + 'topics/' + topic.id + '/'}>
    <span className="card-label">{category.title}</span>
    <h3>{topic.title}</h3><p>{topic.question}</p>
    <span className="card-end">查看专题</span>
  </a>;
}

function CategoryCards({catalog}) {
  return <div className="category-grid">{catalog.categories.map(category => {
    const count = catalog.topics.filter(t => t.primary === category.id).length;
    const related = catalog.topics.filter(t => t.relatedCategories.includes(category.id)).length;
    return <div className="reading-card category-card" key={category.id}>
      <h3>{count || related ? <a href={catalog.baseUrl + 'categories/' + category.id + '/'}>{category.title}</a> : category.title}</h3>
      <p>{category.description}</p>
      <span className="card-label">{count ? count + ' 篇专题' : related ? related + ' 篇关联阅读' : '持续补充'}</span>
    </div>;
  })}</div>;
}

export default function ReadingPage({catalog, selection}) {
  const {baseUrl, categories, topics} = catalog;
  const category = categories.find(c => c.id === selection.id);
  const topic = topics.find(t => t.id === selection.id);
  let title = '需求工程实战指南';
  let description = '面向有经验的产品与业务人员。按需求工程领域找方法，带自己的材料完成实际工作。';
  let content;
  if (selection.kind === 'home') {
    content = <>
      <section className="reading-hero">
        <div className="hero-copy"><span className="eyebrow">REQUIREMENTS / FIELD GUIDE</span>
          <h1>把需求工作，<br/><em>做得有依据。</em></h1>
          <p className="hero-description">{description}</p>
          <div className="reading-actions"><a className="reading-button" href={baseUrl + 'categories/'}>按领域阅读</a><a className="reading-button secondary" href={baseUrl + 'topics/'}>查看全部专题</a></div>
        </div>
        <aside className="hero-note"><span className="card-label">从工作现场开始</span>
          <h2>从一句诉求，<br/>走到可交接的需求。</h2>
          <ul><li>找到真正要处理的问题</li><li>用证据支持判断与取舍</li><li>通过样件、任务和自查验证</li></ul>
          <p>可独立查阅，也可沿体系补充背景。<br/>完整项目选做，无视频与固定课时要求。</p>
        </aside>
      </section>
      <section className="reading-section"><div className="section-heading"><div><span className="eyebrow">KNOWLEDGE AREAS</span><h2>按需求工程领域阅读</h2></div><p>分类是知识位置，专题是完整的工作问题。</p></div><CategoryCards catalog={catalog}/></section>
      <section className="reading-section"><div className="section-heading"><div><span className="eyebrow">FIELD NOTES</span><h2>从一篇完整专题开始</h2></div><a href={baseUrl + 'topics/'}>查看全部专题</a></div><div className="topic-grid">{topics.slice(0, 3).map(t => <TopicCard key={t.id} topic={t} catalog={catalog}/>)}</div></section>
    </>;
  } else if (selection.kind === 'categories') {
    title = '需求工程领域分类';
    content = <><header className="page-heading"><span className="eyebrow">KNOWLEDGE AREAS</span><h1>{title}</h1><p>共 {categories.length} 个领域。遇到具体问题时，选择相关专题独立阅读。</p></header><CategoryCards catalog={catalog}/></>;
  } else if (selection.kind === 'category') {
    title = category.title;
    const main = topics.filter(t => t.primary === category.id);
    const related = topics.filter(t => t.relatedCategories.includes(category.id));
    content = <><header className="page-heading"><a className="breadcrumb" href={baseUrl + 'categories/'}>领域分类</a><h1>{title}</h1><p>{category.description}</p></header>
      {main.length > 0 && <section className="reading-section"><h2>本领域专题</h2><div className="topic-grid">{main.map(t => <TopicCard key={t.id} topic={t} catalog={catalog}/>)}</div></section>}
      {related.length > 0 && <section className="reading-section"><h2>关联阅读</h2><div className="topic-grid">{related.map(t => <TopicCard key={t.id} topic={t} catalog={catalog}/>)}</div></section>}
    </>;
  } else if (selection.kind === 'topics') {
    title = '全部专题';
    content = <><header className="page-heading"><span className="eyebrow">FIELD NOTES</span><h1>完整专题，按需查用。</h1><p>每篇从一个工作问题开始，保留案例推导、小任务与参考自查。</p></header><div className="topic-grid">{topics.map(t => <TopicCard key={t.id} topic={t} catalog={catalog}/>)}</div></>;
  } else if (selection.kind === 'resources') {
    title = '案例、模板与图片资料';
    content = <><header className="page-heading"><span className="eyebrow">CASES & RESOURCES</span><h1>{title}</h1><p>案例保留推导与边界，模板带自己的材料使用。按实际交付的格式查用。</p><div className="resource-jumps"><a href="#cases">正文内案例与样件</a><a href="#templates">工作模板</a><a href="#images">图片资料</a></div></header>
      <section id="cases" className="reading-section"><h2>正文内案例与样件</h2><p className="muted">以下材料嵌在完整专题中，包含初判、修订、小任务与参考自查。案例为教学模拟。</p><div className="topic-grid">{categories.flatMap(c => topics.filter(t => t.primary === c.id)).map(t => <div className="reading-card" key={t.id}><span className="card-label">{categories.find(c => c.id === t.primary).title}</span><h3>{t.title}</h3><p>{t.summary}</p><a href={t.article + (t.headings[0] ? '#' + t.headings[0].id : '')}>阅读案例与样件</a><p className="resource-back"><a href={baseUrl + 'topics/' + t.id + '/'}>专题介绍与配套资料</a></p></div>)}</div></section>
      <section id="templates" className="reading-section"><h2>工作模板</h2><p className="muted">{catalog.templates.length} 份已有 Markdown 工作底稿，含用途、输入和完成检查。下载后可在自己的编辑器中填写。</p><div className="topic-grid">{catalog.templates.map(template => <div className="reading-card" key={template.file}><span className="card-label">{template.categories.map(id => categories.find(c => c.id === id).title).join(' / ')}</span><h3>{template.title}</h3><a href={template.url} download={template.file} aria-label={'下载 ' + template.title + ' Markdown'}>下载 Markdown</a></div>)}</div></section>
      <section id="images" className="reading-section"><h2>图片资料</h2><p className="muted">摘要图片用于回看和分享；完整推导请阅读正文。G04 同时提供完整图片组。</p><div className="topic-grid">{topics.map(t => {const full=t.cards.filter(c => c.purpose==='full').length;const summary=t.cards.filter(c => c.purpose==='summary').length;return <div className="reading-card" key={t.id}><h3>{t.title}</h3><p>{full ? '完整图文 ' + full + ' 张 · ' : ''}摘要 {summary} 张</p><a href={t.images}>查看按顺序排列的图片</a><p className="resource-back"><a href={t.article}>完整 HTML 正文</a></p></div>;})}</div></section>
    </>;
  } else if (selection.kind === 'overview') {
    title = '课程概览与建设进度';
    content = <><header className="page-heading"><span className="eyebrow">COURSE OVERVIEW</span><h1>{title}</h1><p>面向有经验的产品与业务人员，把需求方法串成体系，用自己的材料完成小任务与自查。</p></header>
      <div className="topic-grid">
        <section className="reading-card"><h2>图文内容</h2><p>{topics.length} 篇母稿、图示与完整 HTML 已交付，并有原版浏览器阅读检查记录。G04 另有完整图片组。</p><a href={baseUrl + 'topics/'}>查看全部专题</a></section>
        <section className="reading-card"><h2>网站建设</h2><p>按下方任务记录首版改造、兼容与发布进度。任务完成与真实上线分别核验。</p><a href={catalog.repoUrl + '/issues/15'}>规格与范围</a></section>
        <section className="reading-card"><h2>真实读者效果</h2><p>待验证。记录读者实际完成的任务、遇到的困难与由此产生的修订，技术检查不能替代学习效果。</p></section>
      </div>
      <section className="reading-section"><h2>建设任务</h2><p className="muted">状态来自仓库任务索引的构建快照。最新进展和完成证据请查看对应 Issue。</p>
        <div className="table-scroll" role="region" aria-label="建设任务，可横向阅读" tabIndex="0"><table><thead><tr><th>任务</th><th>当前记录</th></tr></thead><tbody>{catalog.progress.map(task => <tr key={task.id}><td><a href={task.url}>{task.title}</a></td><td>{task.status}</td></tr>)}</tbody></table></div>
      </section>
      <section className="reading-section"><h2>课程结构与历史材料</h2><p>十领域是持续扩展的知识位置。原十模块、三十课教学基线保留参考用途，当前图文路线不要求视频、固定课时或结课评分。</p><div className="reading-actions"><a className="reading-button secondary" href={baseUrl + 'categories/'}>查看领域结构</a><a className="reading-button secondary" href={baseUrl + 'course-map.html'}>查看原课程概览地图</a><a className="reading-button secondary" href={catalog.repoUrl + '/blob/main/' + encodeURI('08_项目维护/课程改版/静态阅读站/任务索引.md')}>查看完整任务索引</a></div></section>
    </>;
  } else if (selection.kind === 'topic') {
    title = topic.title;
    const main = categories.find(c => c.id === topic.primary);
    content = <><header className="page-heading topic-heading"><a className="breadcrumb" href={baseUrl + 'categories/' + main.id + '/'}>{main.title}</a><h1>{title}</h1><p>{topic.question}</p><div className="reading-actions"><a className="reading-button" href={topic.article}>阅读全文</a><a className="reading-button secondary" href={topic.images}>查看图片资料</a></div></header>
      <div className="topic-introduction"><article><h2>这篇处理什么</h2><p>{topic.summary}</p><h2>正文中的内容</h2><ul className="outline-list">{topic.headings.map(h => <li key={h.id}><a href={topic.article + '#' + h.id}>{h.title}</a></li>)}</ul></article>
      <aside className="reading-aside"><h2>带自己的材料来</h2><p>先判断案例中的做法，再完成文中的小任务，最后展开参考自查。</p><p className="muted">案例与数字为教学模拟，不能作为真实项目的批准或收益依据。</p>
        <h3>配套工作底稿</h3>{catalog.templates.filter(t => t.categories.includes(topic.primary)).map(template => <p key={template.file}><a href={template.url} download={template.file}>{template.title}（Markdown）</a></p>)}
        <p><a href={baseUrl + 'resources/'}>查看案例、模板与图片资料</a></p>
        {topic.relatedCategories.length > 0 && <><h3>相关领域</h3>{topic.relatedCategories.map(id => <p key={id}><a href={baseUrl + 'categories/' + id + '/'}>{categories.find(c => c.id === id).title}</a></p>)}</>}
        {topic.background.length > 0 && <><h3>需要背景时先看</h3>{topic.background.map(id => {const t = topics.find(x => x.id === id);return t ? <p key={id}><a href={baseUrl + 'topics/' + id + '/'}>{t.title}</a></p> : null;})}</>}
      </aside></div>
      {topic.continue.some(id => topics.some(t => t.id === id)) && <section className="reading-section"><h2>继续处理</h2><div className="topic-grid">{topic.continue.map(id => topics.find(t => t.id === id)).filter(Boolean).map(t => <TopicCard key={t.id} topic={t} catalog={catalog}/>)}</div></section>}
    </>;
  }
  return <Layout title={title} description={description}><main id="reading-content" className="reading-container">{content}</main></Layout>;
}
