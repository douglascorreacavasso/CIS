"""Teste real via o servidor do CIS; duas páginas existentes, exportação portátil."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import os
from urllib.parse import urlparse
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from test_fluxos_site import FluxosSite

OUT=Path(os.environ.get("CIS_N10_EVIDENCIAS","evidencias-n10")).resolve()
OUT.mkdir(parents=True,exist_ok=True)
def snap(page,name):
    p=OUT/(name+".png")
    page.screenshot(path=str(p),animations="disabled")
    return p
def difference(a,b):
    with Image.open(a) as x, Image.open(b) as y:
        d=ImageChops.difference(x.convert("RGB"),y.convert("RGB"))
        return sum(1 for p in d.getdata() if max(p)>20)/(x.width*x.height)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def new_page(browser,errors,external,**kwargs):
    p=browser.new_page(**kwargs)
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.on("console",lambda e:errors.append(e.text) if e.type=="error" else None)
    p.on("request",lambda r:external.append(r.url) if urlparse(r.url).scheme in ("http","https") and not r.url.startswith(FluxosSite.base+"/") else None)
    p.set_default_timeout(30000)
    return p
def main():
    FluxosSite.setUpClass()
    try:
        with sync_playwright() as p, TemporaryDirectory() as tmp:
            browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
            errors=[];external=[];results={}
            page=new_page(browser,errors,external,viewport={"width":1350,"height":950},accept_downloads=True)
            page.goto(FluxosSite.base,wait_until="domcontentloaded")
            page.locator('#central button[data-c="study"]').click()
            page.locator("#cis-n10-open").click()
            page.locator("#cis-n10-lab[open]").wait_for()
            f1=page.frame_locator("#n10-original");f10=page.frame_locator("#n10-enhanced")
            f1.locator('html[data-cis-nivel="1"]').wait_for(state="attached")
            f10.locator('html[data-cis-nivel="10"]').wait_for(state="attached")
            assert f10.locator(".btn").first.evaluate("(b)=>getComputedStyle(b).backgroundImage.includes('radial-gradient')")
            snap(page,"cis-oficina-n10")
            b=page.locator("#n10-glass")
            rect=b.bounding_box();page.mouse.move(rect["x"]+rect["width"]*.82,rect["y"]+rect["height"]*.4)
            page.wait_for_function('parseFloat(document.querySelector("#n10-glass").style.getPropertyValue("--cis-luz-x"))>65')
            x=b.evaluate("(e)=>e.style.getPropertyValue('--cis-luz-x')")
            assert float(x[:-1])>65
            page.mouse.move(4,4)
            page.wait_for_function('!document.querySelector("#n10-glass").style.getPropertyValue("--cis-luz-x")')
            page.keyboard.press("Tab")
            b.focus()
            assert b.evaluate("(e)=>getComputedStyle(e).outlineStyle")=="solid"
            assert page.locator("#cis-n10-lab .n10materials button:disabled").is_disabled()
            with page.expect_download() as info: page.locator("#n10-export").click()
            file=Path(tmp)/"export.html";info.value.save_as(str(file))
            assert "CISN10" in file.read_text(encoding="utf-8")
            offline=new_page(browser,errors,external,viewport={"width":680,"height":400})
            offline.goto(file.as_uri());assert offline.locator('button[data-cis-material]').count()==3
            assert offline.locator("button").first.evaluate("(e)=>getComputedStyle(e).backgroundImage.includes('radial-gradient')")
            snap(offline,"html-portatil")
            offline.close()
            page.select_option("#n10-site","login_luminaria_neon")
            f10.locator("#lamp").click()
            assert f10.locator("#form").evaluate("(e)=>!e.classList.contains('hidden')")
            with page.expect_download() as info: page.locator("#n10-export-neon").click()
            neon_file=Path(tmp)/"neon-export.html";info.value.save_as(str(neon_file))
            assert "cis-n10-optics.css" not in neon_file.read_text(encoding="utf-8")
            exported_neon=new_page(browser,errors,external,viewport={"width":1000,"height":760})
            exported_neon.goto(neon_file.as_uri())
            assert exported_neon.locator("html").get_attribute("data-cis-nivel")=="10"
            assert exported_neon.locator(".cupula").evaluate("(e)=>getComputedStyle(e).backgroundImage.includes('radial-gradient')")
            exported_neon.get_by_role("button",name="Ligar ou desligar luminária").press("Enter")
            assert exported_neon.locator("#lamp").get_attribute("aria-pressed")=="true"
            exported_neon.get_by_role("button",name="Luz Verde").click()
            assert exported_neon.locator("html").evaluate("(e)=>e.style.getPropertyValue('--luz')")=="#4ade80"
            snap(exported_neon,"neon-optica-exportada")
            exported_neon.close()
            page.locator("#n10-close").click()
            assert not page.locator("#cis-n10-lab").is_visible()
            assert page.locator("#cis-study").is_visible()
            page.close()
            for site in ["login_vidro_v3","login_luminaria_neon"]:
                paths=[]
                for level in [1,10]:
                    q=new_page(browser,errors,external,viewport={"width":1100,"height":800})
                    q.goto(FluxosSite.base+"/web/efeitos_videos/"+site+"/index.html?cis-n10="+str(level),wait_until="networkidle")
                    if site=="login_luminaria_neon":
                        if level==10:
                            assert q.locator("#lamp").get_attribute("aria-pressed")=="false"
                            assert q.locator(".cone").evaluate("(e)=>getComputedStyle(e).opacity")=="0"
                            assert "radial-gradient" in q.locator(".cupula").evaluate("(e)=>getComputedStyle(e).backgroundImage")
                            snap(q,"neon-optica-desligada")
                            q.get_by_role("button",name="Ligar ou desligar luminária").press("Enter")
                            assert q.locator("#lamp").get_attribute("aria-pressed")=="true"
                        else:
                            assert q.locator("#lamp").get_attribute("role") is None
                            assert "radial-gradient" not in q.locator(".cupula").evaluate("(e)=>getComputedStyle(e).backgroundImage")
                            q.locator("#lamp").click()
                        q.wait_for_function("getComputedStyle(document.querySelector('#form')).opacity==='1'")
                        q.wait_for_function("getComputedStyle(document.querySelector('.cone')).opacity==='1'")
                        q.locator("#lamp").screenshot(path=str(OUT/("neon-lampada-n"+str(level)+".png")),animations="disabled")
                    button=q.locator(".btn").first
                    assert button.is_visible()
                    if level==10:
                        assert button.evaluate("(e)=>getComputedStyle(e).backgroundImage.includes('radial-gradient')")
                    q.mouse.move(0,0);q.wait_for_timeout(200)
                    paths.append(snap(q,site+"-n"+str(level)))
                    if site=="login_luminaria_neon":
                        q.locator('.quick-controls button[data-c="#4ade80"]').click()
                        assert q.locator("html").evaluate("(e)=>e.style.getPropertyValue('--luz')")=="#4ade80"
                        if level==10:
                            assert q.get_by_role("button",name="Luz Verde").get_attribute("aria-pressed")=="true"
                            snap(q,"neon-optica-verde")
                            q.get_by_role("button",name="Ligar ou desligar luminária").press("Space")
                            assert q.locator("#lamp").get_attribute("aria-pressed")=="false"
                            q.wait_for_function("getComputedStyle(document.querySelector('.cone')).opacity==='0'")
                    else:
                        q.locator("[data-virar]").first.click()
                        assert "virado" in q.locator("#cena").get_attribute("class")
                    q.close()
                fraction=difference(*paths)
                assert fraction>.0005,(site,fraction)
                results[site]={"pixel_fraction_different_20":fraction,"n1_sha":sha(paths[0]),"n10_sha":sha(paths[1])}
            lamp_diff=difference(OUT/"neon-lampada-n1.png",OUT/"neon-lampada-n10.png")
            assert lamp_diff>.03,lamp_diff
            results["optics"]={"lamp_pixel_fraction_different_20":lamp_diff,"off_on":True,"keyboard":True,"change_color":True,"offline_neon_export":True}
            mobile=new_page(browser,errors,external,viewport={"width":390,"height":844},is_mobile=True,has_touch=True,reduced_motion="reduce")
            mobile.goto(FluxosSite.base+"/web/efeitos_videos/login_luminaria_neon/index.html?cis-n10=10",wait_until="networkidle")
            mobile.locator("#lamp").tap()
            mobile.wait_for_function("getComputedStyle(document.querySelector('#form')).opacity==='1'")
            assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
            btn=mobile.locator(".btn")
            assert btn.evaluate("(e)=>getComputedStyle(e).transitionDuration")=="0s"
            assert mobile.locator(".cone").evaluate("(e)=>getComputedStyle(e).transitionDuration")=="0s"
            btn.scroll_into_view_if_needed()
            snap(mobile,"luminaria-n10-mobile")
            mobile.close()
            assert not errors,errors
            assert not external,external
            results.update({"native_entry":True,"export_html":True,"pointer":True,"keyboard_focus":True,"mobile_reduced_motion":True,"external_requests":external,"errors":errors,"images":{p.name:sha(p) for p in OUT.glob("*.png")}})
            (OUT/"report.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
            print(json.dumps(results,indent=2))
            browser.close()
    finally:
        FluxosSite.tearDownClass()
        FluxosSite.doClassCleanups()
if __name__=="__main__": main()
