"""Exercise generated files in isolated Chromium; bind evidence to their hashes.

This is a software acceptance test, independent of signed-in/browser-preview sessions.
It does not export the shareable PNGs or claim real-device/reader validation.
"""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit
import hashlib
import json
import os
import tempfile

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
EVIDENCE = REPO / '08_项目维护/课程改版/公开内容可读性优化/实施记录/浏览器验收'
WIDTHS = (390, 1280)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def dimensions(page):
    result = page.locator('html').evaluate('e => ({client_width:e.clientWidth, scroll_width:e.scrollWidth})')
    result['overflow'] = result['scroll_width'] > result['client_width'] + 1
    assert not result['overflow'], (page.url, result)
    return result


def capture(page, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(path), type='jpeg', quality=80)


def go(page, address):
    response = page.goto(address, wait_until='networkidle')
    if response:
        assert response.ok, (address, response.status)
    page.evaluate('document.fonts.ready')


def article_controls(page, title, stage):
    expect(page.locator('h1')).to_have_text(title)
    expect(page.locator('.meta')).to_contain_text(stage)
    result = dimensions(page)
    answer = page.locator('article details:not(.toc)').first
    answer.locator('summary').press('Enter')
    expect(answer).to_have_attribute('open', '')
    answer.locator('summary').press('Enter')
    expect(answer).not_to_have_attribute('open', '')
    focus = answer.locator('summary').evaluate('e => ({active:document.activeElement===e, outline:getComputedStyle(e).outlineStyle, outline_width:parseFloat(getComputedStyle(e).outlineWidth)})')
    assert focus['active'] and focus['outline'] != 'none' and focus['outline_width'] > 0, focus
    tables = []
    for table in page.locator('.table-wrap').all():
        scroll = table.evaluate('e => {e.scrollLeft=32;return {client:e.clientWidth,scroll:e.scrollWidth,left:e.scrollLeft}}')
        if scroll['scroll'] > scroll['client'] + 1:
            assert scroll['left'] > 0, scroll
        tables.append(scroll)
    toc = page.locator('details.toc')
    if toc.get_attribute('open') is None:
        toc.locator('summary').press('Enter')
    link = toc.locator('a').first
    target = link.get_attribute('href')
    link.press('Enter')
    page.wait_for_url(lambda url: url.endswith(target))
    expect(page.locator(target)).to_have_count(1)
    result.update(answer_toggle=True, toc=target, keyboard_focus=focus, table_scroll=tables)
    return result


def raw_topics(browser, plans):
    for plan in plans:
        folder = ROOT / 'topics' / plan['id']
        manifest = json.loads((folder / 'delivery.json').read_text())
        record = dict(id=plan['id'], engine='Playwright Chromium', route='isolated generated files (file URL)',
                      real_device=False, published=False, reader_validated=False,
                      article_sha256=digest(folder / 'article.html'), viewports=[], cards=[], screenshots={})
        for width in WIDTHS:
            page = browser.new_page(viewport={'width': width, 'height': 844})
            go(page, (folder / 'article.html').as_uri())
            shot = folder / 'checks' / f'chromium-{width}-top.jpg'
            capture(page, shot)
            record['screenshots'][str(shot.relative_to(folder))] = digest(shot)
            observation = article_controls(page, plan['title'], plan['stage'])
            observation['width'] = width
            record['viewports'].append(observation)
            shot = folder / 'checks' / f'chromium-{width}-keyboard.jpg'
            capture(page, shot)
            record['screenshots'][str(shot.relative_to(folder))] = digest(shot)
            for figure in page.locator('article figure').all():
                figure.scroll_into_view_if_needed()
                dimensions(page)
            figure = page.locator('article figure').first
            if figure.count():
                figure.scroll_into_view_if_needed()
                shot = folder / 'checks' / f'chromium-{width}-diagram.jpg'
                capture(page, shot)
                record['screenshots'][str(shot.relative_to(folder))] = digest(shot)
            page.close()
        page = browser.new_page(viewport={'width': 1080, 'height': 1350})
        for card in manifest['card_pages']:
            go(page, (folder / card['html']).as_uri())
            dimensions(page)
            record['cards'].append(dict(file=card['png'], html=card['html'],
                                        png_sha256=digest(folder / card['png']),
                                        html_sha256=digest(folder / card['html'])))
            # Keep real browser card renders separate from the existing PNG exporter.
            shot = folder / 'checks' / ('chromium-' + Path(card['html']).stem + '.jpg')
            page.screenshot(path=str(shot), type='jpeg', quality=75, full_page=True)
            record['screenshots'][str(shot.relative_to(folder))] = digest(shot)
        go(page, (folder / 'images.html').as_uri())
        images = []
        for image in page.locator('img').all():
            image.scroll_into_view_if_needed()
            expect(image).to_be_visible()
            page.wait_for_function('src => [...document.images].some(i => i.getAttribute("src") === src && i.complete && i.naturalWidth > 0)', arg=image.get_attribute('src'))
            images.append(image.evaluate('e => ({src:e.getAttribute("src"),loaded:e.complete,natural_width:e.naturalWidth})'))
        expected_images = [c['png'] for purpose in ['full', 'summary'] for c in manifest['card_pages'] if c['purpose'] == purpose]
        assert [i['src'] for i in images] == expected_images
        record['gallery'] = {'images': images}
        record['notes'] = ['实际无头 Chromium 执行；390/1280 CSS px，非手机实机。',
                           '正文、目录键盘操作、参考自查开合、图片加载及图卡 HTML 均受检。',
                           '教学 PNG 仍由原排版工具导出；本记录不代表真实读者效果或社交平台发布。']
        page.close()
        write(folder / 'browser-check.json', record)
        print('Browser checked:', plan['id'], flush=True)


def raw_entries(browser, plans):
    modules = json.loads((ROOT / 'modules.json').read_text())
    record = dict(id='guide-integration', engine='Playwright Chromium', route='isolated generated files (file URL)',
                  real_device=False, published=False, reader_validated=False,
                  entry_hashes={'index_sha256': digest(ROOT / 'index.html'), 'course_map_sha256': digest(REPO / 'course-map.html')},
                  viewports=[], screenshots={})
    for width in WIDTHS:
        page = browser.new_page(viewport={'width': width, 'height': 844})
        row = dict(width=width, work_problem_routes=[], module_routes=[])
        for plan in plans:
            go(page, (ROOT / 'index.html').as_uri())
            page.locator('#' + plan['id'] + ' h2 a').click()
            expect(page.locator('h1')).to_have_text(plan['title'])
            assert unquote(urlsplit(page.url).path).endswith('/' + plan['id'] + '/article.html')
            row['work_problem_routes'].append(plan['id'])
        for module in modules:
            for topic in module['topics']:
                go(page, (ROOT / 'index.html').as_uri())
                page.locator('#' + module['id'] + ' a[href="topics/' + topic + '/article.html"]').click()
                expect(page.locator('h1')).to_have_text(next(p['title'] for p in plans if p['id'] == topic))
                row['module_routes'].append(module['id'] + ':' + topic)
        go(page, (ROOT / 'index.html').as_uri())
        row['index'] = dimensions(page)
        shot = ROOT / 'checks' / f'chromium-index-{width}.jpg'
        capture(page, shot)
        record['screenshots'][str(shot.relative_to(ROOT))] = digest(shot)
        go(page, (REPO / 'course-map.html').as_uri())
        row['map'] = dimensions(page)
        details = page.locator('details')
        expect(details).to_have_count(10)
        for detail in details.all():
            detail.locator('summary').press('Enter')
            expect(detail).to_have_attribute('open', '')
            detail.locator('summary').press('Enter')
            expect(detail).not_to_have_attribute('open', '')
        row['map'].update(details_opened=10, details_closed=10)
        page.evaluate('window.scrollTo(0, 0)')
        shot = ROOT / 'checks' / f'chromium-map-{width}.jpg'
        capture(page, shot)
        record['screenshots'][str(shot.relative_to(ROOT))] = digest(shot)
        record['viewports'].append(row)
        page.close()
    write(ROOT / 'integration-check.json', record)


@contextmanager
def built_site():
    # Only serve this isolated build. No live browser session or preview is reused.
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'requirement_better').symlink_to(REPO / 'website/build', target_is_directory=True)
        class QuietHandler(SimpleHTTPRequestHandler):
            def log_message(self, *_args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=tmp))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}'
        finally:
            server.shutdown()
            server.server_close()


def portal(browser):
    catalog = json.loads((REPO / 'website/.generated/catalog.json').read_text())
    record = dict(engine='Playwright Chromium', real_device=False, reader_validated=False,
                  source_commit=os.environ.get('GITHUB_SHA'), build_info=json.loads((REPO / 'website/build/build-info.json').read_text()),
                  viewports=[], screenshots={})
    with built_site() as origin:
        base = origin + catalog['baseUrl']
        for width in WIDTHS:
            page = browser.new_page(viewport={'width': width, 'height': 844}, accept_downloads=True)
            row = dict(width=width, direct_articles=[], category_routes=[], old_topic_redirects=[], downloads=[])
            go(page, origin + catalog['baseUrl'] + '12_%E5%9B%BE%E6%96%87%E5%AE%9E%E6%88%98%E6%8C%87%E5%8D%97/index.html')
            expect(page).to_have_url(base)
            row['old_guide_index_redirect'] = True
            go(page, base)
            expect(page.locator('.topic-card')).to_have_count(12)
            expect(page.locator('.article-group')).to_have_count(10)
            dimensions(page)
            shot = EVIDENCE / f'home-{width}.jpg'
            capture(page, shot)
            record['screenshots'][shot.name] = digest(shot)
            for topic in catalog['topics']:
                go(page, base)
                link = page.locator('#' + topic['id'])
                expect(link.locator('.stage-label')).to_have_text(topic['stage'])
                link.click()
                expect(page.locator('h1')).to_have_text(topic['title'])
                assert unquote(urlsplit(page.url).path) == unquote(topic['article'])
                article_controls(page, topic['title'], topic['stage'])
                expect(page.locator('.reading-site-nav a').first).to_have_attribute('href', catalog['baseUrl'])
                expect(page.locator('.reading-materials a[href="' + topic['images'] + '"]')).to_have_count(1)
                row['direct_articles'].append(topic['id'])
                go(page, base + 'topics/' + topic['id'] + '/')
                expect(page).to_have_url(origin + topic['article'])
                row['old_topic_redirects'].append(topic['id'])
            for category in catalog['categories']:
                go(page, base)
                page.locator('.article-group#' + category['id'] + ' h2 a').click()
                topic = next(t for t in catalog['topics'] if t['primary'] == category['id'])
                page.locator('#' + topic['id']).click()
                expect(page.locator('h1')).to_have_text(topic['title'])
                row['category_routes'].append(category['id'])
            go(page, base + 'resources/')
            dimensions(page)
            expect(page.locator('#templates [download]')).to_have_count(8)
            expect(page.locator('#images .reading-card')).to_have_count(12)
            for template in catalog['templates']:
                with page.expect_download() as event:
                    page.locator('a[download="' + template['file'] + '"]').click()
                download = event.value
                assert download.failure() is None
                path = REPO / 'website/build' / unquote(template['url']).removeprefix(catalog['baseUrl'])
                assert digest(Path(download.path())) == digest(path)
                row['downloads'].append(template['file'])
            go(page, origin + catalog['topics'][3]['images'])
            for image in page.locator('img').all():
                image.scroll_into_view_if_needed()
                page.wait_for_function('src => [...document.images].some(i => i.src === src && i.complete && i.naturalWidth > 0)', arg=image.get_attribute('src') if image.get_attribute('src').startswith('http') else origin + image.get_attribute('src'))
            dimensions(page)
            row['full_gallery_images_loaded'] = page.locator('img').count()
            assert row['full_gallery_images_loaded'] == 12
            record['viewports'].append(row)
            page.close()
    record['accepted'] = True
    write(EVIDENCE / 'site-browser-check.json', record)


def main():
    plans = json.loads((ROOT / 'topics.json').read_text())
    with sync_playwright() as playwright:
        launch = {'headless': True}
        if os.environ.get('CHROMIUM_EXECUTABLE_PATH'):
            launch['executable_path'] = os.environ['CHROMIUM_EXECUTABLE_PATH']
        browser = playwright.chromium.launch(**launch)
        raw_topics(browser, plans)
        raw_entries(browser, plans)
        portal(browser)
        browser.close()
    print('Browser acceptance passed: 12 articles, 45 cards, raw entries and built portal.', flush=True)


if __name__ == '__main__':
    main()
