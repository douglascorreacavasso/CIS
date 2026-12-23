import json,pathlib,os,hashlib
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops
root=pathlib.Path(__file__).parent;proof=root/'proof';proof.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def ck(name,v):assert v,name;checks.append(name)
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True,args=['--disable-gpu','--no-first-run'])
 page=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1)
 page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(('file:','data:')) else r.abort())
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((root/'complexidade_css.html').as_uri())
 # Only the authored decorative layer; hide foreground in evidence generation, restore before A/B.
 page.locator('#foreground').evaluate("e=>e.style.visibility='hidden'")
 page.locator('#decor').screenshot(path=str(root/'cache.png'))
 page.locator('#foreground').evaluate("e=>e.style.visibility=''")
 page.reload();page.wait_for_function("document.getElementById('cached').complete && document.getElementById('cached').naturalWidth===640")
 ck('cache dimensions and exact viewport',page.evaluate('CISComplexity.sizeOK()'))
 base=page.evaluate('CISComplexity.measure()');page.locator('#stage').screenshot(path=str(proof/'baseline.png'))
 page.locator('#cache').click();ck('static cache permitted',page.locator('#stage').get_attribute('data-mode')=='cache')
 cached=page.evaluate('CISComplexity.measure()');page.locator('#stage').screenshot(path=str(proof/'cached.png'))
 with Image.open(proof/'baseline.png') as a,Image.open(proof/'cached.png') as b:
  d=ImageChops.difference(a.convert('RGB'),b.convert('RGB'));hist=d.histogram();pixels=sum(1 for x in d.getdata() if max(x)>0);mae=sum((i%256)*v for i,v in enumerate(hist))/(a.width*a.height*3)
 ck('visual parity within 1 mean RGB',mae<1.0)
 ck('rendered decorative nodes reduced',base['decor_rendered_nodes']==48 and cached['decor_rendered_nodes']==0 and cached['cache_image_rendered'])
 page.locator('#action').focus();page.keyboard.press('Enter');ck('keyboard interaction preserved',page.locator('#action').inner_text()=='Interagir: 1')
 ck('accessible foreground remains',page.get_by_role('heading',name='Conteúdo vivo independente').is_visible() and page.get_by_role('button',name='Interagir: 1').is_visible())
 page.set_viewport_size({'width':768,'height':900});page.wait_for_function("document.querySelector('#stage').dataset.mode==='base'")
 ck('resize invalidates cache',page.locator('#stage').get_attribute('data-mode')=='base')
 page.set_viewport_size({'width':1440,'height':900});page.locator('#dynamic').click();page.locator('#cache').click();ck('dynamic cache rejected',page.locator('#stage').get_attribute('data-mode')=='dynamic')
 dyn=page.evaluate('CISComplexity.metrics()');ck('actual animation detected',dyn['active_animations']==48)
 page.locator('#base').click();page.locator('#cache').click();page.screenshot(path=str(proof/'laboratorio-real.png'),full_page=True)
 mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=2,reduced_motion='reduce')
 mobile.goto((root/'complexidade_css.html').as_uri());mobile.locator('#dynamic').click();ck('reduced motion respected',mobile.evaluate('CISComplexity.metrics().active_animations')==0)
 mobile.locator('#cache').click();ck('different DPR rejected',mobile.locator('#stage').get_attribute('data-mode')=='dynamic')
 ck('no JS errors',not errors)
 browser.close()
report={'checks':checks,'passed':len(checks),'baseline':base,'cache':cached,'dynamic':dyn,'pixels_different':pixels,'mae_rgb':mae,'cache_png_bytes':(root/'cache.png').stat().st_size,'cache_sha256':sha(root/'cache.png'),'scope':'Original synthetic CSS decoration only; no arbitrary interface flattening; rAF observed not direct GPU/paint benchmark; no performance improvement claimed'}
(proof/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
