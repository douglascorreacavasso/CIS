"""Real Chromium, CIS native entry and standalone optical-glass export."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, json, os
from urllib.parse import urlparse
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
from test_fluxos_site import FluxosSite

OUT=Path(os.environ.get("CIS_GLASS_EVIDENCIAS","evidencias-vidro-n10")).resolve()
OUT.mkdir(parents=True,exist_ok=True)
def shot(locator,name):
    p=OUT/(name+".png")
    locator.screenshot(path=str(p),animations="disabled")
    return p
def fraction(a,b):
    with Image.open(a) as x, Image.open(b) as y:
        assert x.size==y.size
        d=ImageChops.difference(x.convert("RGB"),y.convert("RGB"))
        return sum(max(p)>20 for p in d.getdata())/(x.width*x.height)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    FluxosSite.setUpClass()
    try:
        with sync_playwright() as p,TemporaryDirectory() as tmp:
            browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
            errors=[];external=[]
            def make(**args):
                page=browser.new_page(**args)
                page.set_default_timeout(45000)
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.on("console",lambda e:errors.append(e.text) if e.type=="error" else None)
                page.on("request",lambda r:external.append(r.url) if urlparse(r.url).scheme in ("http","https") and not r.url.startswith(FluxosSite.base+"/") else None)
                return page
            page=make(viewport={"width":1350,"height":940},accept_downloads=True)
            page.goto(FluxosSite.base,wait_until="domcontentloaded")
            page.locator('#central button[data-c="study"]').click()
            page.locator("#cis-n10-open").click()
            page.locator("#cis-n10-glass-open").click()
            dlg=page.locator("#cis-glass-optics-dialog")
            board=dlg.locator(".cis-glass-board")
            page.locator('.cis-glass-board[data-optics="snell-fresnel-approximation"]').wait_for()
            controls=board.locator(".cis-glass-action")
            names=["Entrar","Abrir","Salvar","Aplicar","Exportar"]
            assert [b.strip() for b in controls.all_text_contents()]==names
            assert controls.count()==5
            shifts=controls.evaluate_all("(els)=>els.map(e=>({material:e.dataset.glass,shift:Number(e.dataset.maxShift),rendered:e.dataset.rendered,canvas:[e.querySelector('canvas').width,e.querySelector('canvas').height]}))")
            assert all(x["rendered"]=="true" and x["shift"]>6 and x["canvas"][0]>100 for x in shifts),shifts
            # Compare actual rounded-lens displacement in the face and both rims, not appearance metric.
            geo=page.evaluate("()=>[CISGlassN10.geometry(4,40,240,80,1.52),CISGlassN10.geometry(120,40,240,80,1.52),CISGlassN10.geometry(236,40,240,80,1.52)]")
            assert geo[0]["dx"]>6 and geo[2]["dx"]< -6 and abs(geo[1]["dx"])<.1,geo
            contrast=controls.evaluate_all("""els=>els.map(e=>{
              const c=e.querySelector("canvas"),ctx=c.getContext("2d"),pixels=ctx.getImageData(Math.floor(c.width*.30),Math.floor(c.height*.43),Math.floor(c.width*.40),Math.max(1,Math.floor(c.height*.14))).data;
              const linear=x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4};
              const dark=.2126*linear(16)+.7152*linear(37)+.0722*linear(47),q=[];
              for(let i=0;i<pixels.length;i+=4){const lum=.2126*linear(pixels[i])+.7152*linear(pixels[i+1])+.0722*linear(pixels[i+2]);q.push((lum+.05)/(dark+.05))}
              q.sort((a,b)=>a-b);return {material:e.dataset.glass,p10:q[Math.floor(q.length*.10)],median:q[Math.floor(q.length*.50)]};
            })""")
            assert all(c["p10"]>=4.5 for c in contrast),contrast
            page.mouse.move(3,3)
            n10=shot(board,"vidro-n10-cinco")
            shot(dlg,"cis-bancada-vidro-n10")
            for i in range(5):shot(controls.nth(i),"vidro-"+shifts[i]["material"])
            dlg.locator('[data-level="1"]').click()
            page.locator('.cis-glass-board[data-optics="simple"]').wait_for()
            n1=shot(board,"vidro-n1-cinco")
            diff=fraction(n1,n10);assert diff>.01,diff
            dlg.locator('[data-level="10"]').click()
            page.locator('.cis-glass-board[data-optics="snell-fresnel-approximation"]').wait_for()
            for i,name in enumerate(names):
                controls.nth(i).click()
                assert dlg.locator(".cis-glass-status").inner_text()=="Ação de demonstração: "+name
            controls.first.press("Tab")
            controls.nth(1).press("Enter")
            assert dlg.locator(".cis-glass-status").inner_text()=="Ação de demonstração: Abrir"
            assert controls.nth(1).evaluate("(e)=>getComputedStyle(e).outlineStyle")=="solid"
            shot(board,"vidro-n10-foco")
            with page.expect_download() as info: dlg.locator("[data-save]").click()
            portable=Path(tmp)/"vidro.html";info.value.save_as(str(portable))
            assert "CISGlassN10.mount" in portable.read_text(encoding="utf-8")
            page.close()
            mobile=make(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,reduced_motion="reduce")
            mobile.goto(portable.as_uri())
            mobile.locator('.cis-glass-board[data-optics="snell-fresnel-approximation"]').wait_for()
            assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
            mobile.get_by_role("button",name="Salvar",exact=True).tap()
            assert mobile.locator(".cis-glass-status").inner_text()=="Ação de demonstração: Salvar"
            assert mobile.locator(".cis-glass-action").first.evaluate("(e)=>getComputedStyle(e).transitionDuration")=="0s"
            shot(mobile.locator(".cis-glass-board"),"vidro-n10-mobile")
            mobile.close()
            fallback=make(viewport={"width":900,"height":740})
            fallback.add_init_script("HTMLCanvasElement.prototype.getContext=function(){return null}")
            fallback.goto(portable.as_uri())
            fallback.locator('.cis-glass-board[data-optics="fallback"]').wait_for()
            fallback.get_by_role("button",name="Aplicar",exact=True).click()
            assert fallback.locator(".cis-glass-status").inner_text()=="Ação de demonstração: Aplicar"
            shot(fallback.locator(".cis-glass-board"),"vidro-fallback")
            fallback.close();browser.close()
            assert not errors,errors
            assert not external,external
            result={"scope":"Canvas 2D refraction approximation not raytracing","native_entry":True,"five_controls":names,"glass_shifts_css_px":shifts,"center_and_rims":geo,"text_contrast_representative":contrast,"n1_n10_pixel_fraction_different_20":diff,"clicks":5,"keyboard":True,"mobile":True,"reduced_motion":True,"export_offline":True,"fallback":True,"errors":errors,"external_requests":external,"images":{x.name:sha(x) for x in OUT.glob("*.png")}}
            (OUT/"report.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
            print(json.dumps(result,indent=2))
    finally:
        FluxosSite.tearDownClass();FluxosSite.doClassCleanups()
if __name__=="__main__":main()
