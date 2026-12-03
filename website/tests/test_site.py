"""Check the generated reading site at its public static-output boundary."""
from pathlib import Path
from html.parser import HTMLParser
import unittest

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


if __name__ == '__main__':
    unittest.main()
