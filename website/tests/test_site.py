"""Check the generated reading site at its public static-output boundary."""
from pathlib import Path
from html.parser import HTMLParser
import unittest
import json
import tempfile
import shutil
import subprocess

BUILD = Path(__file__).resolve().parents[1] / 'build'
BASE = '/requirement_better/'


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.text = []
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.append(dict(attrs).get('href', ''))

    def handle_data(self, text):
        self.text.append(text)


class ReadingSite(unittest.TestCase):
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
        self.assertEqual(8, len(downloads))
        for url in downloads:
            from urllib.parse import unquote
            self.assertTrue((BUILD / unquote(url.removeprefix(BASE))).is_file())
        text = ''.join(page.text)
        self.assertIn('完整图文 9 张', text)
        self.assertIn('摘要 3 张', text)
        self.assertIn('正文内案例与样件', text)

    def test_maintenance_overview_is_separate_from_reading(self):
        page = Page(BUILD / 'overview/index.html')
        self.assertIn('真实读者效果', ''.join(page.text))
        self.assertIn('https://github.com/Murphy456/requirement_better/issues/15', page.links)
        self.assertIn(BASE + 'course-map.html', page.links)

    def test_all_twelve_topics_are_reachable_once_in_the_catalog(self):
        page = Page(BUILD / 'topics/index.html')
        actual = [url for url in page.links if url.startswith(BASE + 'topics/G')]
        expected = [BASE + 'topics/G' + str(i).zfill(2) + '/' for i in range(1, 13)]
        self.assertCountEqual(expected, actual)
        for i in range(1, 11):
            self.assertTrue((BUILD / ('categories/M' + str(i).zfill(2)) / 'index.html').is_file())

    def test_reader_can_follow_category_to_existing_full_article(self):
        home = Page(BUILD / 'index.html')
        category = Page(BUILD / 'categories/M01/index.html')
        topic = Page(BUILD / 'topics/G01/index.html')
        article = Page(BUILD / '12_图文实战指南/topics/G01/article.html')
        self.assertIn(BASE + 'categories/M01/', home.links)
        self.assertIn(BASE + 'topics/G01/', category.links)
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
            plans.append({'id':'G13','title':'新增专题测试','question':'新的专题能否按分类进入？','background':[],'continue':[]})
            plans_path.write_text(json.dumps(plans, ensure_ascii=False))
            modules = json.loads(modules_path.read_text())
            modules.append({'id':'M11','title':'新增领域测试','topics':['G13']})
            modules_path.write_text(json.dumps(modules, ensure_ascii=False))
            config = json.loads(config_path.read_text())
            config['categoryLabels']['M01']['title'] = '需求基础测试名'
            config_path.write_text(json.dumps(config, ensure_ascii=False))
            original = BUILD.parents[1] / '12_图文实战指南/topics/G01'
            shutil.copytree(original, root / '12_图文实战指南/topics/G13')
            result = self.command(root, Path(tmp) / 'output')
            self.assertEqual(0, result.returncode, result.stderr)
            catalog = json.loads((Path(tmp) / 'output/catalog.json').read_text())
            self.assertEqual('M11', next(t for t in catalog['topics'] if t['id']=='G13')['primary'])
            self.assertEqual('需求基础测试名', next(c for c in catalog['categories'] if c['id']=='M01')['title'])
            self.assertEqual(BASE + '12_%E5%9B%BE%E6%96%87%E5%AE%9E%E6%88%98%E6%8C%87%E5%8D%97/topics/G01/article.html',
                             next(t for t in catalog['topics'] if t['id']=='G01')['article'])

    def test_invalid_registration_fails_with_a_locatable_reason(self):
        cases = [('duplicate','Duplicate topic'), ('category','Invalid primary category'), ('reference','Unknown related topic'), ('resource','Missing content')]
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
                    config['primaryCategories']['G01'] = 'M404'
                elif case == 'reference':
                    plans[0]['background'] = ['G404']
                else:
                    config['templates'] = [{'file':'05_工作模板/not-found.md','categories':['M01']}]
                plans_path.write_text(json.dumps(plans, ensure_ascii=False))
                config_path.write_text(json.dumps(config, ensure_ascii=False))
                result = self.command(root, Path(tmp) / 'output')
                self.assertNotEqual(0, result.returncode)
                self.assertIn(message, result.stderr)


if __name__ == '__main__':
    unittest.main()
