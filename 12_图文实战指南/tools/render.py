"""Export semantic card pages and check actual offline browser behavior."""
from pathlib import Path
import argparse, hashlib, json, os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]

def main():
  args=argparse.ArgumentParser();args.add_argument('--topic',action='append');opts=args.parse_args()
  records=[]
  with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE_PATH'),headless=True,args=['--no-sandbox'])
    try:
      for folder in sorted((ROOT/'topics').iterdir()):
        if not (folder/'delivery.json').exists() or (opts.topic and folder.name not in opts.topic):continue
        manifest=json.loads((folder/'delivery.json').read_text()); record={'id':folder.name,'viewports':[],'cards':[],'published':False,'reader_validated':False,'article_sha256':hashlib.sha256((folder/'article.html').read_bytes()).hexdigest(),'engine':'Playwright + Chromium'}
        for width in [390,1280]:
          page=browser.new_page(viewport={'width':width,'height':844},device_scale_factor=1)
          failures=[];remote=[]
          page.on('pageerror',lambda error:failures.append(str(error)))
          page.on('request',lambda request:remote.append(request.url) if request.url.startswith(('http:','https:')) else None)
          page.goto((folder/'article.html').as_uri());page.evaluate('document.fonts.ready')
          assert page.locator('h1').count()==1
          assert page.locator('article h2').count()>=5
          assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(folder.name,width,'body overflow')
          answer=page.locator('article details').first
          assert answer.count() and not answer.evaluate('(x)=>x.open')
          answer.locator('summary').click();assert answer.evaluate('(x)=>x.open')
          answer.locator('summary').click();assert not answer.evaluate('(x)=>x.open')
          page.locator('.toc summary').click()
          anchor=page.locator('.toc a').first;href=anchor.get_attribute('href');anchor.click()
          assert page.locator(href).count()==1
          assert not failures and not remote,(failures,remote)
          checks=folder/'checks';checks.mkdir(exist_ok=True)
          screenshot=checks/f'width-{width}.png'
          page.screenshot(path=str(screenshot),full_page=True)
          record['viewports'].append({'width':width,'overflow':False,'answer_toggle':True,'toc':True,'external_requests':0,'screenshot':str(screenshot.relative_to(folder))})
          page.close()
        for card in manifest['card_pages']:
          page=browser.new_page(viewport={'width':1080,'height':1350},device_scale_factor=1)
          page.goto((folder/card['html']).as_uri());page.evaluate('document.fonts.ready')
          box=page.locator('.card').bounding_box();assert box and box['width']==1080
          assert page.evaluate('document.documentElement.scrollWidth <= 1080'),(folder.name,card['html'],'card overflow')
          page.locator('.card').screenshot(path=str(folder/card['png']))
          record['cards'].append({'file':card['png'],'html':card['html'],'purpose':card['purpose'],'width':1080,'height':round(box['height']),'png_sha256':hashlib.sha256((folder/card['png']).read_bytes()).hexdigest(),'html_sha256':hashlib.sha256((folder/card['html']).read_bytes()).hexdigest()})
          page.close()
        record['screenshots']={v['screenshot']:hashlib.sha256((folder/v['screenshot']).read_bytes()).hexdigest() for v in record['viewports']}
        (folder/'browser-check.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');records.append(record['id'])
        image_record={'id':folder.name,'engine':'Playwright + Chromium','route':'browser screenshot','cards':record['cards'],'browser_checked':True,'exporter':'tools/render.py','exporter_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        (folder/'image-check.json').write_text(json.dumps(image_record,ensure_ascii=False,indent=2)+'\n')
    finally:browser.close()
  print(json.dumps({'browser_checked':records},ensure_ascii=False))

if __name__=='__main__':main()
