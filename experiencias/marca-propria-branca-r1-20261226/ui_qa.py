import os,sys,json,threading,hashlib,mimetypes,urllib.parse,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
os.environ['CIS_SAIDAS_DIR']=str(ROOT/'ui-data')
import marca_api as API
from playwright.sync_api import sync_playwright
API.OF._gravar({'ligada':False,'cenarios':0,'testes':0,'promovidas':0,'populacao':{}})
calls=[];errs=[]
html=b'<!doctype html><html><body><button id="open" onclick="CIS_abrirMarca()">Abrir a area nativa</button><script src="/web/marca.js"></script></body></html>'
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def send(self,b,typ='application/json',st=200):
  self.send_response(st);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def do_GET(self):
  path=urllib.parse.urlsplit(self.path).path
  if path=='/':return self.send(html,'text/html')
  if path=='/web/marca.js':return self.send((ROOT/'integrated/web/marca.js').read_bytes(),'text/javascript')
  if path.startswith('/saidas/'):
   base=(ROOT/'ui-data').resolve();p=(base/path[len('/saidas/'):]).resolve()
   if p.is_relative_to(base) and p.is_file():return self.send(p.read_bytes(),mimetypes.guess_type(p)[0] or 'application/octet-stream')
  self.send(b'{}',st=404)
 def do_POST(self):
  if not self.path.startswith('/api/marca/'):return self.send(b'{}',st=404)
  n=int(self.headers.get('Content-Length','0'));d=json.loads(self.rfile.read(n));action=self.path.rsplit('/',1)[-1]
  try:
   result=API.tratar_serializado(self.path,d);calls.append((action,True));self.send(json.dumps(result,ensure_ascii=False).encode())
  except Exception as e:
   calls.append((action,False));self.send(json.dumps({'erro':str(e)}).encode(),st=400)
srv=ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{srv.server_port}/'
proof={}
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
  page=browser.new_page(viewport={'width':1366,'height':900},accept_downloads=True)
  page.on('pageerror',lambda e:errs.append(str(e)))
  page.goto(url,wait_until='load');page.locator('#open').click()
  page.locator('#marca-area input[type=file]').set_input_files(str(ROOT/'cases/holdout-9201/observed.png'))
  page.locator('#marca-area .ft.sel').wait_for(timeout=15000)
  proof['native_upload']=True
  stored=next((ROOT/'ui-data/_marca').glob('*/00.png'))
  origin_hash=hashlib.sha256(stored.read_bytes()).hexdigest()
  # Native API rejects preview without explicit own-material approval.
  rejected=page.request.post(url+'api/marca/previa_branco_r1',data={'sessao':stored.parent.name,'idx':0,'marca_propria':False})
  proof['rights_guard_rejects']=rejected.status==400
  page.locator('[data-a=previa-branco-r1]').click()
  proof['ui_rights_guard']=page.locator('.ma-toast').inner_text().find('Confirme')>=0
  # Actual native canvas pointer strokes over one visible authored text copy.
  page.locator('[data-a=ponta]').evaluate("(el)=>{el.value=35;el.dispatchEvent(new Event('input',{bubbles:true}));}")
  p1=page.evaluate('window._maConv(143,45)');p2=page.evaluate('window._maConv(211,47)')
  page.mouse.move(*p1);page.mouse.down();page.mouse.move(*p2,steps=15);page.mouse.up()
  page.wait_for_timeout(1700)
  proof['native_scan_called']=any(a=='escanear' and ok for a,ok in calls)
  page.locator('[data-a=marca-propria-r1]').check()
  page.locator('[data-a=previa-branco-r1]').click()
  box=page.locator('[data-b=previa-branco-r1]')
  box.locator('img[alt="Prévia experimental estimada"]').wait_for(timeout=15000)
  proof['preview_img_loaded']=box.locator('img').evaluate('(e)=>e.complete&&e.naturalWidth===360&&e.naturalHeight===280')
  proof['native_preview_route']=any(a=='previa_branco_r1' and ok for a,ok in calls)
  proof['mask_link']=box.get_by_text('Máscara',exact=True).count()==1
  proof['download_link']=box.get_by_text('Baixar prévia sem substituir original',exact=True).count()==1
  with page.expect_download() as d:box.get_by_text('Baixar prévia sem substituir original',exact=True).click()
  dl=d.value; dl.save_as(str(ROOT/'ui-preview-download.png'));proof['download_bytes']=Path(ROOT/'ui-preview-download.png').stat().st_size>100
  page.screenshot(path=str(ROOT/'ui-preview.png'))
  proof['original_preserved']=hashlib.sha256(stored.read_bytes()).hexdigest()==origin_hash
  proof['no_accepted_result']=not any(stored.parent.glob('00_resultado*'))
  proof['office_disabled']=API.OF._fio is None
  proof['no_page_errors']=not errs
  browser.close()
except Exception as ex:proof['error']=repr(ex)
finally:srv.shutdown();srv.server_close()
proof['calls']=calls;proof['page_errors']=errs
(ROOT/'ui-proof.json').write_text(json.dumps(proof,indent=2),encoding='utf8');print(json.dumps(proof,indent=2))
