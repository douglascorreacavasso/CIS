import pathlib,hashlib,json,threading,functools,os,sys
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
import cv2,numpy as np
import importar_site as IS,gerador as G
R=pathlib.Path(__file__).resolve().parent;Q=R/"qa-real-dom-final";Q.mkdir(exist_ok=False)
original=R/"fixture-original.html";before=original.read_bytes();instrumented=Q/"fixture-measured.html"
instrumented.write_text(before.decode("utf8").replace("</body>",IS.MEDIR+"</body>"),encoding="utf8")
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(Q)));th=threading.Thread(target=srv.serve_forever,daemon=True);th.start();url=f"http://127.0.0.1:{srv.server_port}"
checks={};caps=[]
def ck(name,v):checks[name]=bool(v)
def shot(page,name):
 p=Q/name;page.screenshot(path=str(p),full_page=True);caps.append({"name":name,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",headless=True,args=["--disable-gpu","--disable-extensions","--no-first-run","--disable-background-networking"])
  context=browser.new_context(viewport={"width":480,"height":560},device_scale_factor=1);context.route("**/*",lambda r:r.continue_() if r.request.url.startswith(url+"/") else r.abort())
  page=context.new_page();page.goto(url+"/fixture-measured.html");page.locator("#cis-medidas").wait_for(state="attached",timeout=12000)
  med=json.loads(page.locator("#cis-medidas").text_content());shot(page,"fixture-measured.png")
  els=IS.elementos_medidos(med);fields=[e for e in els if e["tipo"]=="campo"];ck("real_measurement_six_fields",len(fields)==6);ck("role_button_preserved",any(e["tipo"]=="botao" and e["texto"]=="Avançar" for e in els))
  ck("measurement_no_control_values",all("PRIVATE_" not in json.dumps(x) for x in med["itens"] if x.get("tag") in ("input","select","textarea")))
  img=cv2.imdecode(np.frombuffer((Q/"fixture-measured.png").read_bytes(),np.uint8),cv2.IMREAD_COLOR)
  med["H_foto"]=int(img.shape[0]);els=IS.elementos_medidos(med)
  for mode in ("recriado","fiel"):
   folder=Q/mode;folder.mkdir()
   analysis={"elementos":json.loads(json.dumps(els)),"tamanho":[img.shape[1],img.shape[0]],"fundo_escuro":False,"avisos":[]}
   opt={"modo":mode,"base":"css","scanner":False,"catalogo":False,"familia_efeito":False,"extrair_fundo":False,"entrada3d":False,"fundo3d":False,"animacao":"nenhuma","peso":"leve","titulo":"QA controles"}
   out=G.gerar_site(img.copy(),analysis,str(folder),opt)
   page.goto(url+"/"+mode+"/index.html",wait_until="domcontentloaded")
   C=lambda x:page.locator("input[aria-label='"+x+"'],select[aria-label='"+x+"'],textarea[aria-label='"+x+"']")
   sel,ta,mu,em,ro,no=[C(x) for x in ['Categoria','Mensagem','Seleções','E-mail','Referência','Nome']]
   tag=lambda loc:loc.evaluate("(e)=>e.tagName.toLowerCase()")
   ck(mode+"_native_select",tag(sel)=="select");ck(mode+"_native_textarea",tag(ta)=="textarea")
   ck(mode+"_select_label",sel.get_attribute("aria-label")=="Categoria");ck(mode+"_textarea_label",ta.get_attribute("aria-label")=="Mensagem")
   ck(mode+"_select_required",sel.evaluate("(e)=>e.required"));ck(mode+"_textarea_required",ta.evaluate("(e)=>e.required"))
   ck(mode+"_textarea_readonly",ta.evaluate("(e)=>e.readOnly"));ck(mode+"_input_readonly",ro.evaluate("(e)=>e.readOnly"))
   ck(mode+"_email_native_required",tag(em)=="input" and em.evaluate("(e)=>e.type==='email'&&e.required"))
   ck(mode+"_multiple_disabled",tag(mu)=="select" and mu.evaluate("(e)=>e.multiple&&e.disabled"))
   labels=sel.locator("option").all_text_contents();ck(mode+"_option_labels",all(t in labels for t in ["Papel","<img src=x onerror=alert(1)>","Indisponível"]) and "HIDDEN_PRIVATE" not in labels)
   ck(mode+"_disabled_option",sel.locator("option[value='cis-option-3']").evaluate("(e)=>e.disabled"))
   ck(mode+"_xss_escaped",sel.locator("img").count()==0)
   ck(mode+"_normal_text",tag(no)=="input" and no.evaluate("(e)=>e.type==='text'") and no.get_attribute("aria-label")=="Nome")
   html=(folder/"index.html").read_text(encoding="utf8");control_html=page.locator("input,select,textarea").evaluate_all("(els)=>els.map(e=>e.outerHTML).join(' ')")
   ck(mode+"_no_user_values","PRIVATE_" not in control_html and "HIDDEN_PRIVATE" not in control_html)
   ck(mode+"_no_remote_action","invalid.example" not in control_html and page.locator("form[action*='invalid.example']").count()==0)
   # Real keyboard and validity; select has blank fresh value; ArrowDown changes selection, readonly keeps value.
   ck(mode+"_fresh_select_value",sel.input_value()=="");sel.focus();sel.press("ArrowDown");ck(mode+"_keyboard_select",sel.input_value()!="")
   old=ta.input_value();ta.focus();ta.press("A");ck(mode+"_readonly_keyboard",ta.input_value()==old)
   ck(mode+"_disabled_control",mu.is_disabled());em.fill("invalid");ck(mode+"_native_email_validation",em.evaluate("(e)=>e.validity.typeMismatch"))
   no.focus();no.press("Tab");ck(mode+"_tab_focus_moves",not no.evaluate("(e)=>e===document.activeElement"))
   for vw in (390,480,800,1440):
    page.set_viewport_size({"width":vw,"height":560})
    rects=page.locator("input[aria-label],select[aria-label],textarea[aria-label]").evaluate_all("(els)=>els.map(e=>{let r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})")
    overlap=any(max(0,min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0]))*max(0,min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1]))>.5 for i,a in enumerate(rects) for b in rects[i+1:])
    ck(mode+"_no_hitbox_overlap_"+str(vw),len(rects)==6 and not overlap)
   page.set_viewport_size({"width":480,"height":560})
   shot(page,mode+"-controls.png")
  browser.close()
finally:
 srv.shutdown();srv.server_close();th.join(timeout=4)
 ck("original_html_unchanged",original.read_bytes()==before)
 report={"checks":checks,"passed":sum(checks.values()),"total":len(checks),"screenshots":caps,"source_commit":"11072cb0483b4f0284c5df20b333b06b3dfa3667","scope":"browser real MEDIR + elementos_medidos + full gerar_site in both modes + browser native controls; synthetic fixture only"}
 (Q/"dom-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8");print(json.dumps(report,ensure_ascii=True))
if not all(checks.values()):raise AssertionError([k for k,v in checks.items() if not v])

