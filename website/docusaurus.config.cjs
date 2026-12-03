module.exports = {
  title: 'Requirement Better · 需求工程',
  tagline: '把需求工作做得有依据',
  url: 'https://murphy456.github.io',
  baseUrl: process.env.READING_BASE_URL || '/requirement_better/',
  trailingSlash: true,
  favicon: 'favicon.svg',
  organizationName: 'Murphy456',
  projectName: 'requirement_better',
  onBrokenLinks: 'throw',
  i18n: {defaultLocale: 'zh-CN', locales: ['zh-CN']},
  staticDirectories: ['static', '.generated/static'],
  presets: [['classic', {
    docs: false, blog: false, pages: false,
    theme: {customCss: require.resolve('./src/css/custom.css')},
  }]],
  plugins: [require.resolve('./plugins/catalog.cjs')],
  themeConfig: {
    colorMode: {defaultMode: 'light', disableSwitch: true},
    navbar: {
      title: 'Requirement Better',
      logo: {alt: '', src: 'favicon.svg'},
      items: [
        {to: '/categories/', label: '领域分类', position: 'left'},
        {to: '/topics/', label: '全部专题', position: 'left'},
        {to: '/resources/', label: '案例与模板', position: 'left'},
        {to: '/overview/', label: '课程概览', position: 'right'},
        {href: 'https://github.com/Murphy456/requirement_better', label: 'GitHub', position: 'right'},
      ],
    },
    footer: {
      style: 'light',
      links: [{title: '需求工程', items: [
        {label: '领域分类', to: '/categories/'},
        {label: '全部专题', to: '/topics/'},
        {label: '案例与模板', to: '/resources/'},
        {label: '课程概览', to: '/overview/'},
      ]}],
      copyright: '案例为教学模拟。内容交付、网站发布与真实读者效果分别记录。',
    },
  },
};
