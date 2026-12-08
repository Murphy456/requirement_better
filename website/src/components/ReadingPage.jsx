import React, {useEffect} from 'react';
import Layout from '@theme/Layout';
import Head from '@docusaurus/Head';

function TopicCard({topic, catalog}) {
  const category = catalog.categories.find(c => c.id === topic.primary);
  return <a id={topic.id} className="reading-card topic-card" href={topic.article}>
    <div className="topic-labels"><span className="card-label">{category.title}</span><span className="stage-label">{topic.stage}</span></div>
    <h3>{topic.title}</h3><p>{topic.question}</p><span className="card-end">阅读文章 →</span>
  </a>;
}

function ArticleGroups({catalog, categories = catalog.categories}) {
  return <div id="modules" className="article-groups">{categories.map(category => {
    const main = catalog.topics.filter(t => t.primary === category.id);
    if (!main.length) return null;
    return <section className="article-group" id={category.id} key={category.id}>
      <h2><a href={catalog.baseUrl + 'categories/' + category.id + '/'}>{category.title}</a></h2>
      <div className="topic-grid">{main.map(topic => <TopicCard key={topic.id} topic={topic} catalog={catalog}/>)}</div>
    </section>;
  })}</div>;
}

function CourseGroups({catalog, version}) {
  const lessons = catalog.history.lessons.filter(l => l.version === version);
  return <div className="course-groups">{catalog.categories.map(category => {
    const group = lessons.filter(l => l.module === category.id);
    if (!group.length) return null;
    return <section className="reading-section course-group" key={category.id}>
      <h2>{category.title}</h2><div className="topic-grid">{group.map(lesson => <a className="reading-card course-card" href={lesson.url} key={lesson.id}>
        <span className="stage-label">{lesson.stage}</span><h3>{lesson.title}</h3><span className="card-end">阅读完整讲解 →</span>
      </a>)}</div>
    </section>;
  })}</div>;
}

function CourseResources({catalog, version}) {
  const entries = catalog.history.resources.filter(e => e.version === version);
  const groups = [...new Set(entries.map(e => e.role))];
  return <div className="course-resources">{groups.map(role => <section className="reading-section" key={role}>
    <h2>{role}</h2><ul className="resource-list">{entries.filter(e => e.role === role).map(e => <li key={e.source}><a href={e.url}>{e.title}</a></li>)}</ul>
  </section>)}</div>;
}

export default function ReadingPage({catalog, selection}) {
  const {baseUrl, categories, topics} = catalog;
  const category = categories.find(c => c.id === selection.id);
  const topic = topics.find(t => t.id === selection.id);
  useEffect(() => {
    if (selection.kind === 'topic' && topic) window.location.replace(topic.article + window.location.hash);
  }, [selection.kind, topic]);
  let title = '需求工程实战指南';
  let description = '面向有经验的产品与业务人员。从眼前的工作问题出发，找到方法、例子与可用的工作底稿。';
  let content;
  if (selection.kind === 'topic') {
    return <Layout title={topic.title}><Head><meta httpEquiv="refresh" content={'0;url=' + topic.article}/></Head>
      <main className="reading-container"><h1>{topic.title}</h1><a href={topic.article}>打开完整文章</a></main>
    </Layout>;
  }
  if (selection.kind === 'home') {
    content = <><header className="reading-intro"><span className="eyebrow">需求工程实战指南</span>
      <h1>把需求工作，<em>做得有依据。</em></h1><p>{description}</p>
      <p className="muted">按领域查找，点击标题即可阅读。阶段标签提示何时可能用到，不要求按顺序学完。</p>
      <p className="course-entry"><a href={baseUrl + 'course/'}>系统课程 · 三十课完整讲解 →</a><span>按需查用每课，练习选做。</span></p>
    </header><ArticleGroups catalog={catalog}/></>;
  } else if (selection.kind === 'course') {
    title = '系统课程：从问题到交付';
    content = <><header className="page-heading"><h1>{title}</h1><p>三十课按十个需求领域组织。标题直接进入全文，每课就地提供案例材料；阶段标签提示何时可能用到。</p>
      <p><a href={baseUrl + 'course/materials/'}>课程资料与选做练习</a> · <a href={baseUrl + 'course/revisions/'}>讲稿修订参考</a></p>
      <p className="muted">授课预算和分组安排用于备课，自学不设阅读限时。真实试讲与学习效果仍待验证。</p>
    </header><CourseGroups catalog={catalog} version="baseline"/></>;
  } else if (selection.kind === 'course-materials') {
    title = '系统课程资料';
    content = <><header className="page-heading"><h1>{title}</h1><p>核心知识、案例、练习与教学设计各有用途。也可从每课正文直接取得对应资料。</p><a href={baseUrl + 'course/'}>返回三十课目录</a></header><CourseResources catalog={catalog} version="baseline"/></>;
  } else if (selection.kind === 'course-revisions') {
    title = '讲稿修订参考';
    content = <><header className="page-heading"><h1>{title}</h1><p>这里保留候选版讲稿及配套资料，主要使用招聘初筛情境。它与完整讲解分别维护；相同课题不表示两套业务规则可以互换。</p>
      <p><a href={baseUrl + 'course/'}>查看主课程目录</a></p></header><CourseGroups catalog={catalog} version="candidate"/><h2 className="reading-section">候选版配套资料</h2><CourseResources catalog={catalog} version="candidate"/></>;
  } else if (selection.kind === 'categories' || selection.kind === 'topics') {
    title = selection.kind === 'categories' ? '需求工程领域分类' : '实战指南';
    content = <><header className="page-heading"><h1>{title}</h1><p>按工作问题选择文章。每篇可独立阅读，练习选做。</p></header><ArticleGroups catalog={catalog}/></>;
  } else if (selection.kind === 'category') {
    title = category.title;
    const related = topics.filter(t => t.relatedCategories.includes(category.id));
    content = <><header className="page-heading"><a href={baseUrl + '#modules'}>全部领域</a><h1>{title}</h1><p>{category.description}</p></header>
      <ArticleGroups catalog={catalog} categories={[category]}/>
      <section className="reading-section"><h2>系统课程</h2><ul className="resource-list">{catalog.history.lessons.filter(l => l.version === 'baseline' && l.module === category.id).map(l => <li key={l.id}><a href={l.url}>{l.title}</a> <span className="stage-label">{l.stage}</span></li>)}</ul></section>
      {related.length > 0 && <section className="reading-section"><h2>关联阅读</h2><div className="topic-grid">{related.map(t => <TopicCard key={t.id} topic={t} catalog={catalog}/>)}</div></section>}
    </>;
  } else if (selection.kind === 'resources') {
    title = '工作模板与配套图片';
    content = <><header className="page-heading"><h1>{title}</h1><p>案例与推理在文章正文中。这里集中查找已有底稿和图片，也可从对应文章取得。</p></header>
      <section id="templates" className="reading-section"><h2>工作模板</h2><p className="muted">{catalog.templates.length} 份 Markdown 底稿，包含用途、填写提示和完成检查。</p>
        <div className="topic-grid">{catalog.templates.map(template => <div className="reading-card" key={template.file}>
          <span className="card-label">{template.categories.map(id => categories.find(c => c.id === id).title).join(' / ')}</span>
          <h3>{template.title}</h3><a href={template.url} download={template.file}>下载 {template.title}（Markdown）</a>
        </div>)}</div>
      </section>
      <section id="images" className="reading-section"><h2>配套图片</h2><p className="muted">摘要图用于回看和分享；完整推导请读文章。部分文章另有完整图片组，按实际成品标注。</p>
        <div className="topic-grid">{topics.map(t => {
          const full = t.cards.filter(c => c.purpose === 'full').length;
          const summary = t.cards.filter(c => c.purpose === 'summary').length;
          return <div className="reading-card" key={t.id}><h3><a href={t.article}>{t.title}</a></h3>
            <p>{full ? '完整图文 ' + full + ' 张 · ' : ''}摘要 {summary} 张</p><a href={t.images}>查看配套图片</a></div>;
        })}</div>
      </section>
    </>;
  } else if (selection.kind === 'overview') {
    title = '课程概览与建设记录';
    content = <><header className="page-heading"><h1>{title}</h1><p>课程结构、建设状态与实际读者效果分别记录。</p></header>
      <section className="reading-section"><h2>当前阅读内容</h2><p>{topics.length} 篇实务文章，按十领域组织。完整项目与文内练习均为选做。</p><a href={baseUrl + '#modules'}>查看全部文章</a></section>
      <section className="reading-section"><h2>本轮优化</h2><p>改善单篇可读性、作者文风和阅读路径，增加工作阶段提示。</p><a href={catalog.repoUrl + '/issues/23'}>本轮规格与进度</a>
        <div className="table-scroll" role="region" aria-label="建设任务，可横向阅读" tabIndex="0"><table><thead><tr><th>任务</th><th>当前记录</th></tr></thead><tbody>{catalog.progress.map(task => <tr key={task.id}><td><a href={task.url}>{task.title}</a></td><td>{task.status}</td></tr>)}</tbody></table></div>
      </section>
      <section className="reading-section"><h2>真实读者效果</h2><p>待验证。网页可用、实际学习收获和工作改善需要分别取得证据。</p></section>
      <section className="reading-section"><h2>系统课程与历史版本</h2><p>三十课完整讲解已接入独立目录；教学设计、练习和候选讲稿按用途分别查阅。</p>
        <p><a href={baseUrl + 'course/'}>系统课程</a> · <a href={baseUrl + 'course/revisions/'}>讲稿修订参考</a></p>
        <p><a href={catalog.repoUrl + '/issues/24'}>历史课程改写与发布记录</a></p><p><a href={baseUrl + 'course-map.html'}>原课程概览地图</a></p><p><a href={catalog.repoUrl + '/issues/15'}>首版阅读站规格与记录</a></p>
      </section>
    </>;
  }
  return <Layout title={title} description={description}><main id="reading-content" className="reading-container">{content}</main></Layout>;
}
