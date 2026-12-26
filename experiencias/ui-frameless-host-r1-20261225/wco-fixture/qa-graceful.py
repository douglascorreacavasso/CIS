from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import threading,subprocess,os,time,json,sys
root=Path(__file__).resolve().parent; profile=root/'isolated-edge-profile-graceful'; browser=Path(os.environ['ProgramFiles(x86)'])/'Microsoft/Edge/Application/msedge.exe'
manifest={'id':'/cis-shell-fixture','name':'CIS shell QA synthetic','short_name':'CIS QA','start_url':'/','scope':'/','display':'standalone','display_override':['window-controls-overlay'],'theme_color':'#151b28','background_color':'#151b28'}
html='''<!doctype html><html><head><meta charset="utf-8"><link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#151b28"><style>body{margin:0;color:white;background:#151b28;font:16px system-ui}header{display:flex;align-items:center;background:#2b3452;height:44px;padding:0 16px;gap:14px;app-region:drag;-webkit-app-region:drag}header button{app-region:no-drag;-webkit-app-region:no-drag} @media(display-mode:window-controls-overlay){header{position:fixed;left:env(titlebar-area-x,0);top:env(titlebar-area-y,0);width:env(titlebar-area-width,100%);height:env(titlebar-area-height,44px)}}main{padding:25px}</style></head><body><header><b>CIS - fixture visual</b><button id="tool">Controle sintético</button></header><main>Sem projetos reais.</main><script>
(async()=>{const api=navigator.windowControlsOverlay;const previous=localStorage.getItem('cis_fixture');localStorage.setItem('cis_fixture','synthetic-only');const m=await fetch('/manifest.json').then(x=>x.json());const p={overlay_api:!!api,overlay_visible:api?.visible??null,display_overlay:matchMedia('(display-mode:window-controls-overlay)').matches,display_standalone:matchMedia('(display-mode:standalone)').matches,manifest_override:m.display_override[0],previous_fixture:previous,persisted_fixture:localStorage.getItem('cis_fixture'),secure_context:isSecureContext,drag_style:getComputedStyle(document.querySelector('header')).getPropertyValue('app-region'),controls_not_drag:!!document.querySelector('#tool')};await fetch('/receipt',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(p)});})();
</script></body></html>'''
receipts=[];close_proof=[];cv=threading.Condition()
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  if self.path=='/manifest.json':body=json.dumps(manifest).encode();mime='application/manifest+json'
  elif self.path=='/':body=html.encode();mime='text/html; charset=utf-8'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def do_POST(self):
  if self.path!='/receipt':self.send_error(404);return
  d=json.loads(self.rfile.read(int(self.headers['Content-Length'])));self.send_response(200);self.end_headers()
  with cv:receipts.append(d);cv.notify_all()
srv=ThreadingHTTPServer(('127.0.0.1',0),Handler);url=f'http://127.0.0.1:{srv.server_port}/';threading.Thread(target=srv.serve_forever,daemon=True).start()
try:
 for i in range(2):
  args=[str(browser),f'--user-data-dir={profile}',f'--app={url}','--no-first-run','--no-default-browser-check','--disable-sync','--disable-background-mode','--disable-component-update','--disable-features=msEdgeSidebarV2','--window-position=-1300,0','--window-size=1000,680']
  proc=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   with cv:assert cv.wait_for(lambda:len(receipts)>i,timeout=20),'no fixture receipt'
   time.sleep(1)
  finally:
   if proc.poll() is None:
    import ctypes
    from ctypes import wintypes
    u=ctypes.windll.user32; matches=[]
    cbType=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    @cbType
    def visit(hwnd,lparam):
     pid=wintypes.DWORD();u.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
     if pid.value==proc.pid and u.IsWindowVisible(hwnd):matches.append(hwnd)
     return True
    u.EnumWindows(visit,0)
    assert len(matches)==1, 'unexpected own visible window count'
    # Exact synthetic process HWND only; let Chromium flush storage normally.
    assert u.PostMessageW(matches[0],0x0010,0,0)
    try:proc.wait(timeout=15);close_proof.append(True)
    except subprocess.TimeoutExpired:proc.terminate();proc.wait(timeout=10);close_proof.append(False)
   else:close_proof.append(False)
  time.sleep(1)
finally:srv.shutdown();srv.server_close()
result={'schema':'cis.wco.fixture.r2','receipts':receipts,'graceful_close':close_proof,'same_isolated_origin_and_profile':True,'no_real_registration':True,'no_actual_profile_read':True,'no_actual_cis_backend':True,'persisted_after_restart':receipts[0]['previous_fixture'] is None and receipts[1]['previous_fixture']=='synthetic-only','manifest_overlay_requested':all(x['manifest_override']=='window-controls-overlay' for x in receipts),'api_exposed':all(x['overlay_api'] for x in receipts),'overlay_active_uninstalled':all(x['overlay_visible'] for x in receipts)}
(root/'proof-graceful.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result,indent=2))
