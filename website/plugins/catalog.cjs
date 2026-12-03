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
      for (const page of content.routes) {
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
