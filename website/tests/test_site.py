"""Check the generated reading site at its public static-output boundary."""
from pathlib import Path
from html.parser import HTMLParser
import unittest
import json
import tempfile
import shutil
import subprocess
from urllib.parse import quote, unquote

BUILD = Path(__file__).resolve().parents[1] / 'build'
BASE = '/requirement_better/'


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.text = []
        self.article_text = []
        self.in_article = False
        self.interactions = 0
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        if tag == 'article':
            self.in_article = True
        if tag in {'details', 'svg'}:
            self.interactions += 1
        if tag == 'a':
            self.links.append(dict(attrs).get('href', ''))

    def handle_endtag(self, tag):
        if tag == 'article':
            self.in_article = False

    def handle_data(self, text):
        self.text.append(text)
        if self.in_article:
            self.article_text.append(text)


class ReadingSite(unittest.TestCase):
    def test_system_course_titles_open_thirty_complete_lessons(self):
        index = Page(BUILD / 'course/index.html')
        for module in range(1, 11):
            for lesson in range(1, 4):
                route = f'course/lessons/L{module:02}.{lesson:02}/index.html'
                self.assertEqual(1, index.links.count(BASE + route.removesuffix('index.html')))
                self.assertTrue((BUILD / route).exists())
        lesson = Page(BUILD / 'course/lessons/L06.02/index.html')
        text = ''.join(lesson.text)
        self.assertIn('把正常路径和异常写清楚', text)
        self.assertIn('方案与规格', text)
        self.assertIn('旧申请留作失败记录', text)
        self.assertIn('本课用到的材料', text)
        self.assertIn('A-001',text)
        evidence=Page(BUILD / 'course/lessons/L03.02/index.html')
        self.assertIn('抽样复核销售日报',''.join(evidence.text))

    def test_revised_lecture_keeps_its_distinct_retry_rule_and_direct_material_links(self):
        page = Page(BUILD / 'course/revisions/L06.02/index.html')
        text = ''.join(page.article_text)
        self.assertIn('重试语义待确认', text)
        self.assertNotIn('旧申请留作失败记录', text)
        self.assertIn(BASE + 'course/lessons/L06.02/', page.links)
        exercise = Page(BUILD / '11_文稿优化候选版_v1.1/课程知识库/04_练习与评价/A10_综合交付_学员页.html')
        self.assertTrue(any('03_%E8%AF%8A%E6%96%AD%E4%B8%8E%E7%BB%93%E8%AF%BE%E4%BB%BB%E5%8A%A1.html#' in ref for ref in exercise.links))

    def test_transfer_lesson_contains_the_actual_office_opening_hours(self):
        for version in ['lessons','revisions']:
            page=Page(BUILD / f'course/{version}/L10.02/index.html')
            text=''.join(page.text)
            self.assertIn('09:00—18:00',text)
            self.assertIn('08:00—20:00',text)
            self.assertIn('重要访客预约不得因未签到而自动释放',text)

    def test_home_lists_all_twelve_articles_and_stages_without_intro_hops(self):
        home = Page(BUILD / 'index.html')
        for number, stage in enumerate(['明确问题', '调查分析', '明确问题', '调查分析',
                                        '方案与规格', '方案与规格', '验证交付', '验证交付',
                                        '验证交付', '持续改进', '持续改进', '全程适用'], 1):
            topic_id = 'G' + str(number).zfill(2)
            article_url = BASE + quote('12_图文实战指南/topics/' + topic_id + '/article.html')
            self.assertEqual(1, home.links.count(article_url), topic_id)
            article = Page(BUILD / ('12_图文实战指南/topics/' + topic_id + '/article.html'))
            self.assertIn(stage, ''.join(article.text), topic_id)

    def test_home_article_title_opens_full_text_with_stage(self):
        home = Page(BUILD / 'index.html')
        article_url = BASE + '12_%E5%9B%BE%E6%96%87%E5%AE%9E%E6%88%98%E6%8C%87%E5%8D%97/topics/G01/article.html'
        self.assertIn(article_url, home.links)
        article = Page(BUILD / '12_图文实战指南/topics/G01/article.html')
        self.assertIn('明确问题', ''.join(article.text))

    def test_final_artifact_links_and_selected_contents_are_valid(self):
        result = subprocess.run(['python3','scripts/verify_site.py'], cwd=BUILD.parent, capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_bad_final_links_and_unselected_drafts_are_rejected(self):
        for case in ['link','draft','anchor']:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                output = Path(tmp) / 'build'
                shutil.copytree(BUILD, output)
                if case == 'draft':
                    (output / 'unpublished-draft.md').write_text('Unselected draft')
                else:
                    page = output / 'index.html'
                    target = BASE + ('topics/G404/' if case == 'link' else 'topics/G01/#missing-test-anchor')
                    page.write_text(page.read_text() + '<a href="' + target + '">bad fixture</a>')
                result = subprocess.run(['python3','scripts/verify_site.py','--directory',str(output)],
                                        cwd=BUILD.parent,capture_output=True,text=True)
                self.assertNotEqual(0, result.returncode)
                self.assertIn({'link':'missing link or asset','draft':'Outside publishing list','anchor':'missing anchor'}[case], result.stdout)

    def test_existing_templates_and_image_formats_can_be_found(self):
        page = Page(BUILD / 'resources/index.html')
        downloads = [url for url in page.links if '/05_%E5%B7%A5%E4%BD%9C%E6%A8%A1%E6%9D%BF/' in url]
        registered = json.loads((BUILD.parent / 'catalog.json').read_text())['templates']
        self.assertCountEqual([BASE + quote(item['file']) for item in registered], downloads)
        for url in downloads:
            self.assertTrue((BUILD / unquote(url.removeprefix(BASE))).is_file())
        text = ''.join(page.text)
        self.assertIn('完整图文 9 张', text)
        self.assertIn('摘要 3 张', text)
        self.assertIn('配套图片', text)

    def test_maintenance_overview_is_separate_from_reading(self):
        page = Page(BUILD / 'overview/index.html')
        self.assertIn('真实读者效果', ''.join(page.text))
        self.assertIn('https://github.com/Murphy456/requirement_better/issues/15', page.links)
        self.assertIn(BASE + 'course-map.html', page.links)

    def test_every_registered_topic_is_reachable_once_with_baseline_preserved(self):
        page = Page(BUILD / 'topics/index.html')
        actual = [url for url in page.links if '/topics/G' in url and url.endswith('/article.html')]
        registered = json.loads((BUILD.parents[1] / '12_图文实战指南/topics.json').read_text())
        expected = [BASE + quote('12_图文实战指南/topics/' + item['id'] + '/article.html') for item in registered]
        baseline = {BASE + quote('12_图文实战指南/topics/G' + str(i).zfill(2) + '/article.html') for i in range(1, 13)}
        self.assertTrue(baseline <= set(actual))
        self.assertCountEqual(expected, actual)
        for i in range(1, 11):
            self.assertTrue((BUILD / ('categories/M' + str(i).zfill(2)) / 'index.html').is_file())

    def test_original_article_text_and_interactions_are_preserved(self):
        registered = json.loads((BUILD.parents[1] / '12_图文实战指南/topics.json').read_text())
        for topic in registered:
            rel = '12_图文实战指南/topics/' + topic['id'] + '/article.html'
            original, published = Page(BUILD.parents[1] / rel), Page(BUILD / rel)
            self.assertEqual(' '.join(''.join(original.article_text).split()),
                             ' '.join(''.join(published.article_text).split()), topic['id'])
            self.assertEqual(original.interactions, published.interactions, topic['id'])

    def test_reader_can_follow_category_to_existing_full_article(self):
        home = Page(BUILD / 'index.html')
        category = Page(BUILD / 'categories/M01/index.html')
        topic = Page(BUILD / 'topics/G01/index.html')
        article = Page(BUILD / '12_图文实战指南/topics/G01/article.html')
        self.assertIn(BASE + 'categories/M01/', home.links)
        self.assertIn(BASE + quote('12_图文实战指南/topics/G01/article.html'), category.links)
        self.assertIn(BASE + '12_%E5%9B%BE%E6%96%87%E5%AE%9E%E6%88%98%E6%8C%87%E5%8D%97/topics/G01/article.html', topic.links)
        self.assertIn('从一句诉求找到值得解决的问题', ''.join(article.text))
        self.assertIn(BASE, article.links)


class AuthoringCommand(unittest.TestCase):
    def fixture(self, tmp):
        repo = BUILD.parents[1]
        root = Path(tmp) / 'source'
        root.mkdir()
        for child in repo.iterdir():
            if child.name not in {'.git', 'website', '12_图文实战指南'}:
                (root / child.name).symlink_to(child, target_is_directory=child.is_dir())
        (root / 'website').mkdir()
        shutil.copy(repo / 'website/catalog.json', root / 'website/catalog.json')
        guide = root / '12_图文实战指南'
        guide.mkdir()
        for child in (repo / '12_图文实战指南').iterdir():
            if child.name == 'node_modules':
                continue
            if child.name in {'topics.json', 'modules.json'}:
                shutil.copy(child, guide / child.name)
            elif child.name == 'topics':
                (guide / 'topics').mkdir()
                for topic in child.iterdir():
                    (guide / 'topics' / topic.name).symlink_to(topic, target_is_directory=topic.is_dir())
            else:
                (guide / child.name).symlink_to(child, target_is_directory=child.is_dir())
        return root

    def command(self, root, output):
        return subprocess.run(
            ['node', 'scripts/prepare.mjs', '--root', str(root), '--output', str(output)],
            cwd=BUILD.parent, capture_output=True, text=True,
        )

    def test_new_topic_new_category_and_renamed_label_keep_existing_addresses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.fixture(tmp)
            plans_path = root / '12_图文实战指南/topics.json'
            modules_path = root / '12_图文实战指南/modules.json'
            config_path = root / 'website/catalog.json'
            plans = json.loads(plans_path.read_text())
            new_topic = 'G' + str(max(int(item['id'][1:]) for item in plans if item['id'][1:].isdigit()) + 1).zfill(2)
            plans.append({'id':new_topic,'title':'新增专题测试','question':'新的专题能否按分类进入？','background':[],'continue':[],'stage':'全程适用'})
            plans_path.write_text(json.dumps(plans, ensure_ascii=False))
            modules = json.loads(modules_path.read_text())
            new_category = 'M' + str(max(int(item['id'][1:]) for item in modules if item['id'][1:].isdigit()) + 1).zfill(2)
            modules.append({'id':new_category,'title':'新增领域测试','topics':[new_topic]})
            modules_path.write_text(json.dumps(modules, ensure_ascii=False))
            config = json.loads(config_path.read_text())
            config['categoryLabels']['M01']['title'] = '需求基础测试名'
            config_path.write_text(json.dumps(config, ensure_ascii=False))
            original = BUILD.parents[1] / '12_图文实战指南/topics/G01'
            shutil.copytree(original, root / '12_图文实战指南/topics' / new_topic)
            result = self.command(root, Path(tmp) / 'output')
            self.assertEqual(0, result.returncode, result.stderr)
            catalog = json.loads((Path(tmp) / 'output/catalog.json').read_text())
            self.assertEqual(new_category, next(t for t in catalog['topics'] if t['id']==new_topic)['primary'])
            self.assertEqual('需求基础测试名', next(c for c in catalog['categories'] if c['id']=='M01')['title'])
            self.assertEqual(BASE + '12_%E5%9B%BE%E6%96%87%E5%AE%9E%E6%88%98%E6%8C%87%E5%8D%97/topics/G01/article.html',
                             next(t for t in catalog['topics'] if t['id']=='G01')['article'])

    def test_invalid_registration_fails_with_a_locatable_reason(self):
        cases = [('duplicate','Duplicate topic'), ('category','Invalid primary category'), ('reference','Unknown related topic'), ('stage','Unknown work stage'), ('resource','Missing content')]
        for case, message in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root = self.fixture(tmp)
                plans_path = root / '12_图文实战指南/topics.json'
                config_path = root / 'website/catalog.json'
                plans = json.loads(plans_path.read_text())
                config = json.loads(config_path.read_text())
                if case == 'duplicate':
                    plans.append(plans[0])
                elif case == 'category':
                    config['primaryCategories']['G01'] = 'M_UNREGISTERED'
                elif case == 'reference':
                    plans[0]['background'] = ['G_UNREGISTERED']
                elif case == 'stage':
                    plans[0]['stage'] = '必须先完成的关卡'
                else:
                    config['templates'] = [{'file':'05_工作模板/not-found.md','categories':['M01']}]
                plans_path.write_text(json.dumps(plans, ensure_ascii=False))
                config_path.write_text(json.dumps(config, ensure_ascii=False))
                result = self.command(root, Path(tmp) / 'output')
                self.assertNotEqual(0, result.returncode)
                self.assertIn(message, result.stderr)


if __name__ == '__main__':
    unittest.main()
