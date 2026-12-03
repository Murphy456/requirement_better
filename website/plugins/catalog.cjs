const fs = require('node:fs');
const path = require('node:path');

module.exports = function readingCatalog(context) {
  return {
    name: 'reading-catalog',
    loadContent() {
      return JSON.parse(fs.readFileSync(path.join(context.siteDir, '.generated/catalog.json'), 'utf8'));
    },
    async contentLoaded({content, actions}) {
      const catalog = await actions.createData('catalog.json', JSON.stringify(content));
      const pages = [
        {route: '', kind: 'home'},
        {route: 'categories/', kind: 'categories'},
        {route: 'topics/', kind: 'topics'},
        {route: 'overview/', kind: 'overview'},
        {route: 'resources/', kind: 'resources'},
        ...content.categories.filter(c => content.topics.some(t => t.primary === c.id || t.relatedCategories.includes(c.id)))
          .map(c => ({route: 'categories/' + c.id + '/', kind: 'category', id: c.id})),
        ...content.topics.map(t => ({route: 'topics/' + t.id + '/', kind: 'topic', id: t.id})),
      ];
      for (const page of pages) {
        const selection = await actions.createData((page.route.replaceAll('/', '-') || 'home') + '.json', JSON.stringify(page));
        actions.addRoute({
          path: context.baseUrl + page.route,
          exact: true,
          component: '@site/src/components/ReadingPage.jsx',
          modules: {catalog, selection},
        });
      }
    },
  };
};
