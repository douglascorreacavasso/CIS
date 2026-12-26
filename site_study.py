"""CIS: user-authorized website study and independent offline mirror. No automatic weights/training."""
import base64, ctypes, hashlib, html, http.client, ipaddress, json, os, pathlib, re, secrets, socket, ssl, subprocess, threading, time, urllib.parse, uuid, zipfile
from html.parser import HTMLParser
import espelho_site as mirror
from baixar_site import estilo_do_site
from caminhos_cis import SAIDAS
P=pathlib.Path
# Runtime references only; local config is never published with source.
try:
    _cfg=json.loads((P(__file__).parent/"config"/"site-study-runtime.json").read_text(encoding="utf8"))
except (OSError,ValueError):_cfg={}
for name in ("CIS_RIP_CORE","CIS_NODE_EXE","CIS_EDGE_EXE","CIS_SITE_STUDY_ROOT"):
    if name not in os.environ and isinstance(_cfg.get(name),str):os.environ[name]=_cfg[name]
ROOT=P(os.environ.get("CIS_SITE_STUDY_ROOT",str(P(SAIDAS).parent/"CIS-Aprendizado-Sites"))).resolve()
LOCK=threading.RLock(); TOKEN=secrets.token_urlsafe(32); ACTIVE=None
PRIVATE=re.compile(r"(?i)(?:^|/)(?:admin|login|logout|signin|account|auth|password|token|secret|private|api|checkout|profile)(?:/|$)")
MAX_BYTES=24*1024*1024; MAX_FILE=3*1024*1024; MAX_FILES=80
def sha(p): return hashlib.sha256(P(p).read_bytes()).hexdigest()
def atomic(p,obj):
    p=P(p); t=p.with_name(p.name+".tmp"); t.write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding="utf8"); os.replace(t,p)
def read(p): return json.loads(P(p).read_text(encoding="utf8"))
def jobpath(j):
    if not re.fullmatch(r'[a-f0-9]{32}',j or ""): raise ValueError("Identificador inválido")
    return ROOT/j
def _origin(s):
    u=urllib.parse.urlsplit(s); port=u.port or (443 if u.scheme=="https" else 80)
    decoded=urllib.parse.unquote(urllib.parse.unquote(u.path))
    if u.username or u.password or not u.hostname or u.query or u.fragment or PRIVATE.search(decoded) or re.search(r"(?i)(?:^|/)(?:\.|[^/]*\.(?:env|pem|key|pfx|p12|sqlite|db|bak|config|ini|log))(?:/|$)",decoded) or len(s)>900: raise ValueError("URL pública sem contas, login, segredos ou parâmetros exigida")
    if u.scheme not in ("http","https"): raise ValueError("Somente HTTP(S)")
    return (u.scheme,u.hostname.lower(),port)
class Fetch:
    def __init__(self,url,stop):
        self.origin=_origin(url);self.stop=stop;self.total=0;self.requests=0;self.denied=[];self.pressure=None
        qa=os.environ.get("CIS_SITE_STUDY_QA_ORIGIN","")
        self.qa=(qa and self.origin==_origin(qa) and self.origin[1]=="127.0.0.1")
        if not self.qa and self.origin[0]!="https": raise ValueError("HTTPS público obrigatório; HTTP local apenas QA autorizado")
        ips=socket.getaddrinfo(self.origin[1],self.origin[2],type=socket.SOCK_STREAM)
        addresses={x[4][0] for x in ips};
        if not addresses or (not self.qa and any(not ipaddress.ip_address(a).is_global for a in addresses)): raise ValueError("Endereço não público recusado")
        self.ip=sorted(addresses)[0];self.robots=None
    def __call__(self,url,headers,limit):
        if self.stop.is_set():return 499,{},b""
        try:_guard()
        except RuntimeError as e:self.pressure=str(e);self.stop.set();return 499,{},b""
        if _origin(url)!=self.origin:return 403,{},b""
        u=urllib.parse.urlsplit(url); isrobots=u.path=="/robots.txt"
        if not isrobots and self.robots is not True: return 403,{},b""
        if self.total>=MAX_BYTES or self.requests>=MAX_FILES+2:return 413,{},b""
        self.requests+=1
        host=self.origin[1];port=self.origin[2]
        # Pin resolved address and verify TLS host; no redirects/proxy/cookies/auth.
        sock=socket.create_connection((self.ip,port),timeout=10)
        if self.origin[0]=="https": sock=ssl.create_default_context().wrap_socket(sock,server_hostname=host)
        c=http.client.HTTPConnection(host,port,timeout=10);c.sock=sock
        try:
            c.request("GET",u.path or "/",headers={"User-Agent":"CIS","Accept":"*/*","Connection":"close"})
            r=c.getresponse();h={k.lower():v for k,v in r.getheaders()};status=r.status
            if isrobots:self.robots=status in (200,404,410)
            if status!=200:return status,h,b""
            typ=h.get("content-type","").split(";")[0].lower()
            allowed=typ in ("text/html","text/css","text/plain","application/javascript","text/javascript","application/x-javascript","application/xhtml+xml","image/png","image/jpeg","image/gif","image/webp","image/svg+xml","image/x-icon","font/woff","font/woff2","application/font-woff","application/octet-stream")
            if not allowed or (typ=="text/plain" and not isrobots) or (typ=="application/octet-stream" and not re.search(r'\.(woff2?|ttf|otf)$',u.path,re.I)):return 415,h,b""
            maxn=min(limit,MAX_FILE,MAX_BYTES-self.total); b=r.read(maxn+1)
            if len(b)>maxn:return 413,h,b""
            self.total+=len(b);return status,h,b
        finally:c.close()
def _guard():
    if os.name=="nt":
        class MEM(ctypes.Structure):_fields_=[("len",ctypes.c_ulong),("load",ctypes.c_ulong),("total",ctypes.c_ulonglong),("avail",ctypes.c_ulonglong),("unused",ctypes.c_ulonglong*4),("extended",ctypes.c_ulonglong)]
        m=MEM();m.len=ctypes.sizeof(m);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        if m.avail<8*1024**3:raise RuntimeError("RAM livre abaixo de 8GB")
        def ticks():
            a,b,c=ctypes.c_ulonglong(),ctypes.c_ulonglong(),ctypes.c_ulonglong()
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(a),ctypes.byref(b),ctypes.byref(c)):raise RuntimeError("CPU guard indisponível")
            return a.value,b.value+c.value
        a,b=ticks();time.sleep(.18);c,d=ticks()
        if d>b and 100*(1-(c-a)/(d-b))>=65:raise RuntimeError("CPU acima de 65%")
def _bridge(mode,*args):
    env=os.environ.copy()
    if not env.get("CIS_RIP_CORE"):raise RuntimeError("RIP real não configurado")
    if not env.get("CIS_EDGE_EXE"):
        for p in (P(os.environ.get("ProgramFiles(x86)","C:/Program Files (x86)"))/"Microsoft/Edge/Application/msedge.exe",P(os.environ.get("ProgramFiles","C:/Program Files"))/"Microsoft/Edge/Application/msedge.exe"):
            if p.is_file():env["CIS_EDGE_EXE"]=str(p);break
    r=subprocess.run([env.get("CIS_NODE_EXE","node"),str(P(__file__).with_name("rip_site_bridge.cjs")),mode,*map(str,args)],env=env,capture_output=True,text=True,timeout=38,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if r.returncode:raise RuntimeError("RIP/preview indisponível: "+r.stderr[-300:])
    return json.loads(r.stdout.strip().splitlines()[-1])
class StaticPreview(HTMLParser):
    """Rebuild static HTML safely, no scripts, events, forms, embeds, URLs or external fetches."""
    skip={"script","iframe","object","embed","noscript","template","base","meta","link","svg","math","video","audio"}
    def __init__(self):super().__init__(convert_charrefs=True);self.out=[];self.block=[];self.void={"area","br","hr","img","input","wbr","source","col"}
    def handle_starttag(self,tag,attrs):
        if self.block:
            if tag==self.block[-1]:self.block.append(tag)
            return
        if tag in self.skip:
            if tag not in {"base","meta","link","embed"}:self.block.append(tag)
            return
        if tag in {"html","head","body"}:return
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,40}',tag):return
        a=[]
        for k,v in attrs:
            if v is not None and k in {"class","id","style","width","height","alt","type","role","title","colspan","rowspan","placeholder","disabled"}:a.append(f'{k}="{html.escape(v,quote=True)}"')
        self.out.append("<"+tag+(" "+" ".join(a) if a else "")+">")
    def handle_endtag(self,tag):
        if self.block:
            if tag==self.block[-1]:self.block.pop()
            return
        if tag not in self.skip|self.void|{"html","head","body"} and re.fullmatch(r'[a-z][a-z0-9-]{0,40}',tag):self.out.append("</"+tag+">")
    def handle_data(self,d):
        if not self.block:self.out.append(html.escape(d))
def safe_preview(src,out):
    parser=StaticPreview();parser.feed(src.read_text(encoding="utf8",errors="replace")[:500000]); css=[]
    for f in sorted(src.parent.rglob("*.css"))[:20]:
        if ".cis_espelho" not in f.parts:css.append(f.read_text(encoding="utf8",errors="replace")[:100000])
    style="\n".join(css).replace("</style","<\\/style")
    doc='<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:; script-src \'none\'; form-action \'none\'; base-uri \'none\'"><style>'+style+'</style>'+"".join(parser.out)
    p=out/"preview-static.html";p.write_text(doc,encoding="utf8");return _bridge("measure",p,out)
def _downloads():
    override=os.environ.get("CIS_SITE_STUDY_DEST")
    if override:return P(override)
    if os.name=="nt":
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            try:return P(os.path.expandvars(winreg.QueryValueEx(k,"{374DE290-123F-4565-9164-39C4925E467B}")[0]))
            except OSError:pass
    return P.home()/"Downloads"
def _destination(s):
    d=P(s).expanduser() if s else _downloads()
    if not d.is_absolute() or str(d).startswith("\\\\") or not d.is_dir():raise ValueError("Escolha pasta local existente")
    d=d.resolve(); windows=P(os.environ.get("SystemRoot","C:/Windows")).resolve()
    for ban in (windows,P(__file__).parent.resolve(),ROOT):
        if d==ban or ban in d.parents:raise ValueError("Destino protegido")
    return d
def _events(job,items,kind="evidence"):
    return [dict(kind=kind,projectId="cis-site-study",projectLabel="CIS — referências",courseId="css-design",courseLabel="Design e CSS",topic=i["label"],evidence=json.dumps({"job":job["id"],"origin":job["url"],"item":i["id"],"value":i["value"]},ensure_ascii=False),source="cis:site-study",outcome="observado; sem treino" if kind=="evidence" else i["feedback"]) for i in items]
def _record(path,j,events):
    ROOT.mkdir(parents=True,exist_ok=True); data=path/"graph-event.json";atomic(data,{"events":events});return _bridge("graph",data,ROOT/"rip-learning-graph.json")
def _items(est,mirror_dir):
    patterns={"vidro":r"backdrop-filter\s*:[^;}{]+","gradiente":r"(?:linear|radial|conic)-gradient\([^;}{]+","sombra":r"box-shadow\s*:[^;}{]+","animacao":r"@keyframes\s+[\w-]+|animation(?:-duration|-timing-function)?\s*:[^;}{]+","transicao":r"transition(?:-duration|-timing-function)?\s*:[^;}{]+","transformacao_3d":r"perspective[^;}{]+|rotate[XY]\([^;}{]+|translate3d\([^;}{]+","grade":r"display\s*:\s*grid","flex":r"display\s*:\s*flex","fixo":r"position\s*:\s*(?:fixed|sticky)","rolagem_suave":r"scroll-behavior\s*:[^;}{]+|scroll-snap[^;}{]+"}
    files=[]
    for f in sorted(mirror_dir.rglob("*")):
        if f.is_file() and ".cis_espelho" not in f.parts and f.suffix.lower() in (".css",".html",".htm") and f.name!="INDICE_ESPELHO.html":
            files.append((f.relative_to(mirror_dir).as_posix(),sha(f),f.read_text(encoding="utf8",errors="replace")[:500000]))
    def examples(kind,key):
        pat=patterns.get(key) if kind=="efeitos" else re.escape(str(key))
        if not pat:return []
        out=[]
        for name,h,text in files:
            for m in re.finditer(pat,text,re.I):
                out.append({"file":name,"sha256":h,"line":text.count("\n",0,m.start())+1,"snippet":m.group(0)[:160]})
                if len(out)>=3:return out
        return out
    out=[]
    for kind in ("fontes","cores","tamanhos","cantos","efeitos","blocos"):
        vals=est.get(kind,{}); vals=vals.items() if isinstance(vals,dict) else vals
        for key,n in vals:out.append({"id":hashlib.sha256((kind+"|"+str(key)).encode()).hexdigest()[:16],"label":kind+" · "+str(key),"kind":kind,"value":key,"count":n,"feedback":None,"evidence":examples(kind,key)})
    return out
def _run(path,j,fetch,stop,dest):
    global ACTIVE
    def update(**changes):
        with LOCK:j.update(changes,updated=time.time());atomic(path/"status.json",j)
    try:
        update(state="running",phase="Espelho CIS (estudo RIP/HTTrack)");_guard();mirror_dir=path/"source"
        def log(msg):update(message=str(msg)[:180],downloaded=fetch.requests,bytes=fetch.total)
        rel=mirror.espelhar(j["url"],str(mirror_dir),profundidade=j["depth"],escopo="endereco",recursos_externos=False,regras="-*/admin/* -*/login/* -*/api/* -*.zip -*.exe -*.pdf",max_arquivos=MAX_FILES,max_bytes=MAX_BYTES,max_por_arquivo=MAX_FILE,max_segundos=150,atraso=.5,tentativas=0,respeitar_robots=True,progresso=log,abrir=fetch,sem_query=False)
        if stop.is_set():update(state="cancelled",phase=fetch.pressure or "Cancelado no limite da requisição; parcial isolado");return
        start=rel.get("pagina_inicial")
        if not start:raise RuntimeError("Sem página inicial autorizada; respeitado bloqueio HTTP/robots")
        src=(mirror_dir/start).resolve()
        if mirror_dir.resolve() not in src.parents or not src.is_file():raise ValueError("Entrada insegura")
        manifest=[]
        for f in sorted(mirror_dir.rglob("*")):
            if f.is_file() and ".cis_espelho" not in f.parts and f.name!="INDICE_ESPELHO.html":manifest.append({"path":f.relative_to(mirror_dir).as_posix(),"sha256":sha(f),"bytes":f.stat().st_size})
        man={"schema":"cis-offline-mirror/1","origin":j["url"],"entry":start,"files":manifest,"report":{k:rel.get(k) for k in ["arquivos","paginas","recursos","bytes","parou_por","erros","bloqueados_robots"]},"limitations":"No server/login, unresolved links remain external; scripts are captured but never executed by CIS preview."}
        atomic(path/"manifest.json",man)
        if j["mode"]=="html":
            update(phase="Empacotando espelho verificado")
            package=dest/("CIS-site-"+j["id"][:12]+".zip")
            with zipfile.ZipFile(package,"x",zipfile.ZIP_DEFLATED,compresslevel=3) as z:
                for e in manifest:z.write(mirror_dir/e["path"],e["path"])
                z.write(path/"manifest.json","CIS-MANIFEST.json")
            with zipfile.ZipFile(package) as z:
                if z.testzip():raise RuntimeError("Falha no ZIP")
                for e in manifest:
                    if hashlib.sha256(z.read(e["path"])).hexdigest()!=e["sha256"]:raise RuntimeError("Falha SHA")
            update(state="completed",phase="Pacote verificado",package=str(package),package_sha256=sha(package),files=len(manifest),pages=rel["paginas"]);return
        update(phase="CIS: observando CSS e estrutura")
        est=estilo_do_site(str(mirror_dir));items=_items(est,mirror_dir);atomic(path/"observations.json",items)
        _guard();update(phase="RIP: medindo layout estático, scripts e rede bloqueados",items=items)
        try:rip=safe_preview(src,path)
        except Exception as e:rip={"unavailable":str(e)}
        if stop.is_set():update(state="cancelled",phase="Cancelado antes de registrar aprendizado");return
        update(phase="Registrando evidências no grafo RIP real",rip=rip)
        try:graph=_record(path,j,_events(j,items))
        except Exception as e:graph={"unavailable":str(e)}
        update(state="completed",phase="Observações persistidas (não é treino)",graph=graph,files=len(manifest),pages=rel["paginas"])
    except Exception as e:update(state="failed",phase="Interrompido",error=str(e)[:500])
    finally:
        with LOCK:ACTIVE=None
def preference_summary():
    result={}
    for f in ROOT.glob("*/status.json"):
        try:
            j=read(f)
            if j.get("state")!="completed":continue
            for i in j.get("items",[]):
                v=i.get("feedback")
                if v not in ("gostei","não gostei"):continue
                a=result.setdefault(i["id"],{"label":i["label"],"value":i["value"],"gostei":0,"não gostei":0,"origins":[]})
                a[v]+=1
                a["origins"].append({"url":j["url"],"job":j["id"],"feedback":v,"at":i.get("feedback_at"),"evidence":i.get("evidence",[])})
        except (ValueError,OSError,KeyError):continue
    return sorted(result.values(),key=lambda x:(x["gostei"]-x["não gostei"],x["label"]),reverse=True)
def dispatch_get(rota,q):
    if rota=="/api/site-study/status":
        ROOT.mkdir(parents=True,exist_ok=True);jobs=[]
        for f in sorted(ROOT.glob("*/status.json"),key=lambda p:p.stat().st_mtime,reverse=True)[:20]:
            try:
                j=read(f)
                if j["state"] in ("running","queued") and (ACTIVE is None or ACTIVE[0]!=j["id"]):j["state"]="interrupted";j["phase"]="Processo terminou; parcial preservado"
                jobs.append(j)
            except Exception:pass
        return {"csrf":TOKEN,"jobs":jobs,"downloads":str(_downloads()),"active":ACTIVE[0] if ACTIVE else None,"preferences":preference_summary()}
    raise ValueError("Rota desconhecida")
def dispatch_post(rota,d):
    global ACTIVE
    with LOCK:
        if rota=="/api/site-study/pick":
            # Explicit button click only; native folder dialog in separate local child.
            code="import tkinter as tk;from tkinter import filedialog;r=tk.Tk();r.withdraw();r.attributes('-topmost',True);print(filedialog.askdirectory(parent=r,mustexist=True));r.destroy()"
            import sys
            x=subprocess.run([sys.executable,"-c",code],capture_output=True,text=True,timeout=120,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if x.returncode:raise RuntimeError("Seletor indisponível; digite a pasta")
            picked=x.stdout.strip()
            return {"path":str(_destination(picked)) if picked else ""}
        if rota=="/api/site-study/start":
            if ACTIVE:raise ValueError("Uma tarefa de cada vez")
            if d.get("confirmed") is not True or d.get("mode") not in ("learn","html"):raise ValueError("Autorização e modo necessários")
            _guard();u=str(d.get("url","")).strip();stop=threading.Event();fetch=Fetch(u,stop);dest=_destination(d.get("destination")) if d["mode"]=="html" else None
            j={"id":uuid.uuid4().hex,"url":u,"mode":d["mode"],"depth":max(0,min(2,int(d.get("depth",1)))),"state":"queued","phase":"Preparando","updated":time.time()}
            path=jobpath(j["id"]);path.mkdir(parents=True);atomic(path/"status.json",j);ACTIVE=(j["id"],stop)
            threading.Thread(target=_run,args=(path,j,fetch,stop,dest),daemon=True).start();return j
        if rota=="/api/site-study/cancel":
            if not ACTIVE or ACTIVE[0]!=d.get("id"):raise ValueError("Sem tarefa ativa")
            ACTIVE[1].set();return {"ok":True}
        if rota=="/api/site-study/feedback":
            path=jobpath(d.get("id"));j=read(path/"status.json")
            if j["state"]!="completed" or d.get("feedback") not in ("gostei","não gostei"):raise ValueError("Seleção inválida")
            item=next((i for i in j.get("items",[]) if i["id"]==d.get("item")),None)
            if not item:raise ValueError("Item desconhecido")
            if item.get("feedback")==d["feedback"]:return j
            item["feedback"]=d["feedback"];item["feedback_at"]=time.time()
            # CIS keeps its own evidence+preference; RIP additionally records explicit feedback.
            atomic(path/"observations.json",j["items"])
            try:j["feedback_graph"]=_record(path,j,_events(j,[item],"exercise"))
            except Exception as e:j["feedback_graph"]={"unavailable":str(e)}
            atomic(path/"status.json",j);return j
        raise ValueError("Rota desconhecida")
