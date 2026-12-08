"""Exercise real historical reading and optional presentation in isolated Chromium."""
from pathlib import Path
import hashlib
import json
import os
import sys
from urllib.parse import quote, unquote

from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'12_图文实战指南/tools'))
from check_browser import built_site, go, dimensions, capture

OUT=ROOT/'08_项目维护/课程改版/历史课程可读性优化/浏览器验收'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    catalog=json.loads((ROOT/'website/.generated/catalog.json').read_text())
    registry=json.loads((ROOT/'website/catalog.json').read_text())['history']
    report={'engine':'Playwright Chromium','source_commit':os.environ.get('GITHUB_SHA'),
            'real_device':False,'reader_validated':False,'accepted':False,'viewports':[],
            'source_hashes':{},'screenshots':{}}
    for name in registry['sources']+['website/catalog.json','website/scripts/history.mjs','website/scripts/history.css','website/scripts/history-controls.js','website/scripts/prepare.mjs','website/src/components/ReadingPage.jsx','website/src/css/custom.css','website/docusaurus.config.cjs']:
        report['source_hashes'][name]=digest(ROOT/name)
    with sync_playwright() as p, built_site() as origin:
        options={'headless':True}
        if os.environ.get('CHROMIUM_EXECUTABLE_PATH'):options['executable_path']=os.environ['CHROMIUM_EXECUTABLE_PATH']
        browser=p.chromium.launch(**options)
        for width in [390,1280]:
            page=browser.new_page(viewport={'width':width,'height':844})
            viewport={'width':width,'lessons':[],'legacy_urls':[],'resources':[]}
            for version,route in [('baseline','course/'),('candidate','course/revisions/')]:
                index=origin+catalog['baseUrl']+route
                go(page,index)
                expect(page.locator('.course-card')).to_have_count(30)
                dimensions(page)
                shot=OUT/f'{version}-index-{width}.jpg';capture(page,shot)
                report['screenshots'][shot.name]=digest(shot)
                for lesson in [l for l in catalog['history']['lessons'] if l['version']==version]:
                    go(page,index)
                    page.locator('.course-card').filter(has_text=lesson['title']).click()
                    expect(page).to_have_url(origin+lesson['url'])
                    expect(page.locator('h1')).to_have_text(lesson['title'])
                    expect(page.locator('meta[name="history-source-sha256"]')).to_have_attribute('content',digest(ROOT/lesson['source']))
                    expect(page.locator('.meta').first).to_contain_text(lesson['stage'])
                    expect(page.locator('section.lesson-materials')).to_have_count(1)
                    row={'id':lesson['id'],'version':version,**dimensions(page)}
                    shot=OUT/f'{version}-{lesson["id"]}-{width}.jpg';capture(page,shot)
                    report['screenshots'][shot.name]=digest(shot)
                    timed=page.locator('article .lesson-section[data-time]:not([data-time=""])')
                    for section in timed.all():expect(section).to_be_visible()
                    toc=page.locator('details.toc')
                    toc.locator('summary').press('Enter')
                    link=toc.locator('a').first;anchor=link.get_attribute('href');link.press('Enter')
                    page.wait_for_url(lambda value:unquote(value).endswith(unquote(anchor)))
                    expect(page.locator('[id='+json.dumps(anchor[1:],ensure_ascii=False)+']')).to_have_count(1)
                    row['toc']=True
                    notes=page.locator('details.teaching-note').first
                    notes.locator('summary').press('Enter');expect(notes).to_have_attribute('open','')
                    notes.locator('summary').press('Enter');expect(notes).not_to_have_attribute('open','')
                    row['notes']=True
                    focus=notes.locator('summary').evaluate('e => ({active:document.activeElement===e,style:getComputedStyle(e).outlineStyle,width:parseFloat(getComputedStyle(e).outlineWidth)})')
                    assert focus['active'] and focus['style']!='none' and focus['width']>0
                    row['keyboard_focus']=focus
                    for table in page.locator('.table-wrap').all():
                        scroll=table.evaluate('e=>{e.scrollLeft=32;return {client:e.clientWidth,scroll:e.scrollWidth,left:e.scrollLeft}}')
                        if scroll['scroll']>scroll['client']+1:assert scroll['left']>0
                    page.locator('#presentation-toggle').press('Enter')
                    expect(page.locator('#presentation-toggle')).to_have_attribute('aria-pressed','true')
                    expect(timed.first).to_be_visible()
                    for section in timed.all()[1:]:expect(section).not_to_be_visible()
                    for section in timed.all()[1:]:
                        page.locator('#next').press('Enter');expect(section).to_be_visible()
                    expect(page.locator('#next')).to_be_disabled()
                    page.keyboard.press('Escape')
                    expect(page.locator('#presentation-toggle')).to_have_attribute('aria-pressed','false')
                    for section in timed.all():expect(section).to_be_visible()
                    row['presentation']=True
                    dimensions(page)
                    viewport['lessons'].append(row)
                    print(f'History browser: {width} {version} {lesson["id"]}',flush=True)
            # Every old HTML address is served. Representative old pages also run the controls.
            for legacy in registry['legacyHtml']:
                address=origin+catalog['baseUrl']+'/'.join(quote(part) for part in legacy['file'].split('/'))
                response=page.request.get(address)
                assert response.ok,(legacy['file'],response.status)
                assert 'history-source' in response.text()
                viewport['legacy_urls'].append(legacy['file'])
                if legacy['lesson'] in ['L01.01','L06.02'] or legacy['lesson'] is None:
                    go(page,address);dimensions(page)
                    if legacy['lesson']:
                        page.locator('#presentation-toggle').click();expect(page.locator('#next')).to_be_enabled()
                        page.locator('#next').click();page.keyboard.press('Escape')
                        expect(page.locator('#presentation-toggle')).to_have_attribute('aria-pressed','false')
                    else:expect(page.locator('main a')).to_have_count(3)
            for resource in catalog['history']['resources']:
                if resource['source'].endswith(('02_分析与建模参考.md','A04_业务模型_参考样件.md','02_评分量规.md')):
                    go(page,origin+resource['url']);dimensions(page)
                    if resource['source'].endswith(('02_分析与建模参考.md','A04_业务模型_参考样件.md')):
                        expect(page.locator('svg')).to_have_count(1)
                        expect(page.locator('code.language-mermaid')).to_have_count(0)
                        bounds=page.locator('svg').evaluate('svg=>{const b=svg.viewBox.baseVal;return [...svg.querySelectorAll("text")].map(t=>{const r=t.getBBox();return {text:t.textContent,inside:r.x>=b.x&&r.y>=b.y&&r.x+r.width<=b.x+b.width&&r.y+r.height<=b.y+b.height}})}')
                        assert all(b['inside'] for b in bounds),bounds
                        page.locator('svg').scroll_into_view_if_needed()
                    shot=OUT/f'{resource["version"]}-{Path(resource["source"]).stem}-{width}.jpg';capture(page,shot)
                    report['screenshots'][shot.name]=digest(shot)
                    viewport['resources'].append(resource['source'])
            report['viewports'].append(viewport)
            page.close()
        browser.close()
    report['accepted']=True
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'history-browser-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'history_browser_accepted':True,'lessons_per_viewport':60,'viewports':[390,1280]},ensure_ascii=False))


if __name__=='__main__':main()
