# -*- coding: utf-8 -*-
r"""(01/12/2026, pedido do doug) CIS ↔ OCROTA: o CIS monta o site que o Ocrota especificou, com o desenho e o movimento
EXATOS do vídeo, e corrige pelo feedback do Ocrota até ele aprovar. Contrato: E:\PROJETOS\CIS\CONTRATO_OCROTA_CIS\CONTRATO_V1.md

  python ocrota_site.py montar   <pasta>            pedido.json (+ quadros) → site\index.html + resposta.json (+ captura\ se pedido)
  python ocrota_site.py ajustar  <pasta>            feedback.json → ajustes.json (somando) → monta de novo
  python ocrota_site.py capturar <pasta> [--fps 10] fotografa o site com o relógio parado em cada instante (mesmo tamanho da tela)

O relógio das animações é um só (window.CIS_RELOGIO): o site toca sozinho, e a captura para o relógio em cada instante,
então o quadro do site no tempo t é sempre o mesmo (dá para comparar com o vídeo quadro a quadro).
Infraestrutura do Claude; não é aprendizado autônomo do Nerael."""
import glob
import html
import json
import os
import shutil
import subprocess
import sys
import time

PY_PLAYWRIGHT = r"C:\Users\Douglas\AppData\Local\Python\pythoncore-3.14-64\python.exe"   # Python com o Playwright


def _ler(p, padrao=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def _gravar(p, obj):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def _quadros(pasta, peca, destino):
    """copia os quadros da peça para site/assets/<id>/ e devolve a lista de caminhos relativos ao site"""
    os.makedirs(destino, exist_ok=True)
    saida = []
    if peca.get("gif"):
        from PIL import Image, ImageSequence
        im = Image.open(os.path.join(pasta, peca["gif"]))
        for k, q in enumerate(ImageSequence.Iterator(im)):
            arq = os.path.join(destino, "%03d.png" % k)
            q.convert("RGBA").save(arq)
            saida.append(arq)
    elif peca.get("quadros"):
        for k, src in enumerate(sorted(glob.glob(os.path.join(pasta, peca["quadros"], "*.png")))):
            arq = os.path.join(destino, "%03d.png" % k)
            shutil.copy2(src, arq)
            saida.append(arq)
    elif peca.get("imagem"):
        src = os.path.join(pasta, peca["imagem"])
        if os.path.isfile(src):
            arq = os.path.join(destino, "000" + os.path.splitext(src)[1])
            shutil.copy2(src, arq)
            saida.append(arq)
    return saida


def _do_spec(pasta):
    """spec.json no formato do OCROTA (ponte_cis, proposta dele de 01/12) → pedido interno. Caixas e trajetos em FRAÇÃO
    da tela viram px; sprites em sprites/<id>.gif|.webp ou sprites/<id>/*.png (quadros RGBA)."""
    s = _ler(os.path.join(pasta, "spec.json"))
    if not s:
        return None
    tam = s.get("tamanho") or s.get("tela") or [1080, 1920]
    W, H = (float(tam[0]), float(tam[1])) if isinstance(tam, (list, tuple)) else (float(tam.get("w")), float(tam.get("h")))

    def px(c):
        if not c:
            return [0, 0, W, H]
        c = [float(v) for v in c[:4]]
        return [c[0] * W, c[1] * H, c[2] * W, c[3] * H] if max(c) <= 1.0001 else c
    fundo = s.get("fundo")
    tela = dict(w=W, h=H)
    if isinstance(fundo, dict):
        if fundo.get("cor"):
            tela["fundo"] = fundo["cor"]
        if fundo.get("imagem") and os.path.isfile(os.path.join(pasta, fundo["imagem"])):
            tela["fundo_imagem"] = fundo["imagem"]
    elif isinstance(fundo, str) and fundo.lower().endswith((".png", ".jpg", ".webp")):
        tela["fundo_imagem"] = fundo
    elif isinstance(fundo, str):
        tela["fundo"] = fundo
    elif os.path.isfile(os.path.join(pasta, "fundo.png")):
        tela["fundo_imagem"] = "fundo.png"
    pecas = []
    for k, e in enumerate(s.get("elementos") or []):
        t = e.get("tipo") or "texto"
        p = dict(id=e.get("id") or "e%d" % k, tipo={"link": "botao", "botão": "botao", "button": "botao"}.get(t, t),
                 z=e.get("z", 5), caixa=px(e.get("caixa")), texto=e.get("texto"), cor=e.get("cor"), acao=e.get("acao"),
                 fonte=e.get("fonte"), tamanho=(float(e["tamanho"]) * (W if float(e["tamanho"]) <= 1 else 1)) if e.get("tamanho") else None,
                 peso=e.get("peso"), imagem=e.get("imagem"), forma=e.get("forma"), borda=e.get("borda"),
                 ancora=[float(e["ancora"][0]) * W, float(e["ancora"][1]) * H] if e.get("ancora") and max(e["ancora"]) <= 1.0001 else e.get("ancora"),
                 comprimento=(float(e["comprimento"]) * H if float(e["comprimento"]) <= 1.0001 else float(e["comprimento"])) if e.get("comprimento") else None,
                 espessura=e.get("espessura"), puxador=e.get("puxador"), liga=e.get("liga"), limiar=e.get("limiar"),
                 mola=e.get("mola"), so_quando=e.get("so_quando"), cor_ligado=e.get("cor_ligado"),
                 transparente=bool(e.get("transparente")) or None)
        pecas.append({k2: v for k2, v in p.items() if v is not None})
    dur = float(s.get("duracao_s") or 0)
    for k, a in enumerate(s.get("animacoes") or []):
        sid = a.get("sprite") or a.get("id") or "a%d" % k
        p = dict(id=a.get("id") or sid, tipo="sprite", z=a.get("z", 6), caixa=px(a.get("caixa")), fps=a.get("fps") or 12)
        base = os.path.splitext(sid)[0]
        if a.get("quadros_png") and os.path.isdir(os.path.join(pasta, a["quadros_png"])):
            p["quadros"] = a["quadros_png"].rstrip("/\\")
        elif os.path.isdir(os.path.join(pasta, "sprites", base)):
            p["quadros"] = os.path.join("sprites", base)
        else:
            for ext in (".gif", ".webp", ".png"):
                if os.path.isfile(os.path.join(pasta, "sprites", base + ext)):
                    p["gif"] = os.path.join("sprites", base + ext)
                    break
        ini = float(a.get("inicio_s") or 0)
        mov = a.get("movimento") or []
        if mov:
            tr = []
            for m in mov:
                t_, x_, y_ = float(m[0]), float(m[1]), float(m[2])
                esc_ = float(m[3]) if len(m) > 3 else 1.0
                op_ = float(m[4]) if len(m) > 4 else 1.0
                if x_ <= 1.0001 and y_ <= 1.0001:
                    x_, y_ = x_ * W, y_ * H
                tr.append([ini + t_, x_, y_, esc_, 0.0, op_])
            p["trajeto"] = tr
            dur = max(dur, tr[-1][0])
        if ini > 0:
            p["aparece"] = [ini, 1e9]
        if a.get("gatilho"):
            p["gatilho"] = a["gatilho"]
        pecas.append(p)
    return dict(id=os.path.basename(os.path.normpath(pasta)), versao_pedido=s.get("versao"), tela=tela,
                duracao_s=dur or 6.0, laco=bool(s.get("laco", True)), pecas=pecas, formato="ocrota_spec",
                capturar=s.get("capturar"))


def montar(pasta, capturar_tambem=True):
    pedido = _ler(os.path.join(pasta, "pedido.json")) or _do_spec(pasta)
    if not pedido:
        raise SystemExit("sem pedido.json nem spec.json em %s" % pasta)
    ajustes = _ler(os.path.join(pasta, "ajustes.json"), {}) or {}
    anterior = _ler(os.path.join(pasta, "resposta.json"), {}) or {}
    versao = int(anterior.get("versao_site") or 0) + 1
    site = os.path.join(pasta, "site")
    if os.path.isdir(os.path.join(site, "assets")):
        shutil.rmtree(os.path.join(site, "assets"))
    os.makedirs(os.path.join(site, "assets"), exist_ok=True)
    tela = pedido.get("tela") or {}
    W, H = float(tela.get("w") or 1080), float(tela.get("h") or 1920)
    avisos, dados = [], []
    for p in pedido.get("pecas") or []:
        pid = str(p.get("id"))
        arqs = _quadros(pasta, p, os.path.join(site, "assets", pid)) if p.get("tipo") in ("sprite", "imagem", "botao") else []
        if p.get("tipo") == "sprite" and not arqs:
            avisos.append("peça %s: sprite sem quadros (faltou o desenho)" % pid)
        aj = ajustes.get(pid) or {}
        dados.append(dict(id=pid, tipo=p.get("tipo"), z=int(p.get("z") or 1), caixa=p.get("caixa") or [0, 0, W, H],
                          trajeto=p.get("trajeto") or [], suave=p.get("suave") or "linear", fps=float(p.get("fps") or 12),
                          quadros=[os.path.relpath(a, site).replace("\\", "/") for a in arqs], aparece=p.get("aparece"),
                          texto=p.get("texto") or "", fonte=p.get("fonte") or "", tamanho=p.get("tamanho") or 32,
                          cor=p.get("cor") or "#fff", peso=p.get("peso") or 400, forma=p.get("forma"), borda=p.get("borda"),
                          gatilho=p.get("gatilho") or "auto", ancora=p.get("ancora"), comprimento=p.get("comprimento"),
                          espessura=p.get("espessura") or 3, puxador=p.get("puxador") or {}, liga=p.get("liga") or "",
                          limiar=p.get("limiar"), mola=p.get("mola") or {}, so_quando=p.get("so_quando") or "",
                          cor_ligado=p.get("cor_ligado") or "", transparente=bool(p.get("transparente")),
                          acao=p.get("acao") or "", aj=dict(dx=float(aj.get("dx", 0)), dy=float(aj.get("dy", 0)),
                                                            dt=float(aj.get("dt", 0)), fator=float(aj.get("fator", 1)),
                                                            rotacao=float(aj.get("rotacao", 0)))))
    fundo = tela.get("fundo") or "#000"
    fundo_img = ""
    if tela.get("fundo_imagem") and os.path.isfile(os.path.join(pasta, tela["fundo_imagem"])):
        shutil.copy2(os.path.join(pasta, tela["fundo_imagem"]), os.path.join(site, "assets", "fundo" + os.path.splitext(tela["fundo_imagem"])[1]))
        fundo_img = "assets/fundo" + os.path.splitext(tela["fundo_imagem"])[1]
    cfg = dict(W=W, H=H, duracao=float(pedido.get("duracao_s") or 0), laco=bool(pedido.get("laco", True)), pecas=dados)
    page = PAGINA.replace("__TITULO__", html.escape(str(pedido.get("id") or "réplica"))) \
        .replace("__FUNDO__", html.escape(str(fundo))) \
        .replace("__FUNDOIMG__", ("background-image:url(%s);background-size:100%% 100%%;" % fundo_img) if fundo_img else "") \
        .replace("__RAZAO__", "%g / %g" % (W, H)) \
        .replace("__CFG__", json.dumps(cfg, ensure_ascii=False).replace("<", "\\u003c"))
    open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(page)
    resp = dict(id=pedido.get("id"), versao_pedido=pedido.get("versao_pedido"), versao_site=versao, arquivo="site/index.html",
                pecas=len(dados), avisos=avisos, ajustes=ajustes, quando=time.strftime("%Y-%m-%dT%H:%M:%S"), capturas=None)
    if capturar_tambem and (pedido.get("capturar") or {}).get("fps"):
        n = capturar(pasta, float(pedido["capturar"]["fps"]))
        resp["capturas"] = "captura/" if n else None
        resp["n_capturas"] = n
    _gravar(os.path.join(pasta, "resposta.json"), resp)
    _gravar(os.path.join(pasta, "pronto.json"), dict(rodada=versao, arquivo="site/index.html", avisos=avisos,
                                                     relogio="window.CIS_RELOGIO.parar(t) para o quadro do tempo t"))
    with open(os.path.join(pasta, "historico.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(quem="CIS", acao="montou", versao_site=versao, avisos=avisos, quando=resp["quando"]), ensure_ascii=False) + "\n")
    print("CIS: site v%d montado (%d peças) em %s" % (versao, len(dados), os.path.join(site, "index.html")))
    return resp


def ajustar(pasta):
    fb = _ler(os.path.join(pasta, "feedback.json"))
    if not fb:     # formato do Ocrota: feedback_<k>.json (o maior k)
        fs = sorted(glob.glob(os.path.join(pasta, "feedback_*.json")), key=lambda f: int("".join(c for c in os.path.basename(f) if c.isdigit()) or 0))
        fb = _ler(fs[-1]) if fs else None
        if fb and fb.get("faltas") and not fb.get("pecas"):
            fb["pecas"] = fb["faltas"]
    if not fb:
        raise SystemExit("sem feedback")
    with open(os.path.join(pasta, "historico.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(quem="Ocrota", acao="feedback", **fb), ensure_ascii=False) + "\n")
    if fb.get("aprovado"):
        print("Ocrota aprovou: vai para a revisão do doug")
        return None
    aj = _ler(os.path.join(pasta, "ajustes.json"), {}) or {}
    # unidade de dx/dy: fração da tela no formato do Ocrota (spec.json), px no pedido.json (ou "unidade" explícita)
    pedido = _ler(os.path.join(pasta, "pedido.json")) or _do_spec(pasta) or {}
    fr = (fb.get("unidade") or ("fracao" if pedido.get("formato") == "ocrota_spec" else "px")) == "fracao"
    Wt, Ht = float((pedido.get("tela") or {}).get("w") or 1), float((pedido.get("tela") or {}).get("h") or 1)
    for e in fb.get("pecas") or []:
        if fr:
            e = dict(e)
            if "dx" in e:
                e["dx"] = float(e["dx"]) * Wt
            if "dy" in e:
                e["dy"] = float(e["dy"]) * Ht
        a = aj.setdefault(str(e.get("id")), {})
        if "dx" in e:
            a["dx"] = a.get("dx", 0) + float(e["dx"])
        if "dy" in e:
            a["dy"] = a.get("dy", 0) + float(e["dy"])
        if "dt" in e:
            a["dt"] = a.get("dt", 0) + float(e["dt"])
        if "fator" in e:
            a["fator"] = a.get("fator", 1) * float(e["fator"])
        if "rotacao" in e:
            a["rotacao"] = a.get("rotacao", 0) + float(e["rotacao"])
    _gravar(os.path.join(pasta, "ajustes.json"), aj)
    return montar(pasta)


def capturar(pasta, fps=10.0):
    """fotografa o site com o relógio parado em t = 0, 1/fps, 2/fps … até a duração (tamanho da tela)."""
    pedido = _ler(os.path.join(pasta, "pedido.json")) or _do_spec(pasta) or {}
    tela = pedido.get("tela") or {}
    W, H = int(tela.get("w") or 1080), int(tela.get("h") or 1920)
    dur = float(pedido.get("duracao_s") or 0)
    out = os.path.join(pasta, "captura")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    estados = (pedido.get("capturar") or {}).get("estados")
    if estados:
        return _capturar_estados(pasta, out, W, H, estados, fps)
    tempos = [k / fps for k in range(int(dur * fps) + 1)] if dur > 0 else [0.0]
    url = "file:///" + os.path.abspath(os.path.join(pasta, "site", "index.html")).replace("\\", "/")
    roteiro = (
        "import json,sys\nfrom playwright.sync_api import sync_playwright\n"
        "url,out,W,H,ts=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),json.loads(sys.argv[5])\n"
        "with sync_playwright() as p:\n"
        "    b=p.chromium.launch(); pg=b.new_page(viewport={'width':W,'height':H})\n"
        "    pg.goto(url); pg.wait_for_function('window.CIS_RELOGIO && window.CIS_RELOGIO.pronto')\n"
        "    for k,t in enumerate(ts):\n"
        "        pg.evaluate('t=>window.CIS_RELOGIO.parar(t)', t); pg.screenshot(path='%s/%04d.png'%(out,k))\n"
        "    b.close()\n")
    r = subprocess.run([PY_PLAYWRIGHT, "-c", roteiro, url, out, str(W), str(H), json.dumps(tempos)], capture_output=True, text=True)
    if r.returncode != 0:
        print("captura falhou:", r.stderr[-800:])
        return 0
    _gravar(os.path.join(out, "tempos.json"), tempos)
    return len(tempos)


def _capturar_estados(pasta, out, W, H, estados, fps):
    """um quadro parado em cada estado + 2 s puxando a corda na diagonal (ocrota_captura_estados.py, Python com Playwright)"""
    url = "file:///" + os.path.abspath(os.path.join(pasta, "site", "index.html")).replace("\\", "/")
    roteiro = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocrota_captura_estados.py")
    r = subprocess.run([PY_PLAYWRIGHT, roteiro, url, out, str(W), str(H), json.dumps(estados), str(fps)], capture_output=True, text=True)
    if r.returncode != 0:
        print("captura falhou:", r.stderr[-800:])
        return 0
    _gravar(os.path.join(out, "estados.json"), dict(estados=estados, corda="corda_*.png: 1 s puxando na diagonal + 1 s de mola", fps=fps))
    try:
        return int(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return 0


PAGINA = r"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITULO__ · CIS</title>
<style>
html,body{margin:0;height:100%;background:#000}
body{display:flex;align-items:center;justify-content:center}
#palco{position:relative;aspect-ratio:__RAZAO__;width:min(100vw,calc(100vh * (__RAZAO__)));overflow:hidden;background:__FUNDO__;__FUNDOIMG__container-type:inline-size}
.peca{position:absolute;transform-origin:50% 50%;will-change:transform,left,top,opacity}
.peca img{display:block;width:100%;height:100%;pointer-events:none;user-select:none}
.peca.botao{cursor:pointer}
.peca.texto{white-space:pre-wrap;line-height:1.15}
.so-ligado{visibility:hidden}body.ligado .so-ligado{visibility:visible}body.ligado .so-desligado{visibility:hidden}
</style></head><body><div id="palco"></div>
<script>
(function(){
const C=__CFG__, palco=document.getElementById('palco'), els={}, imgs={};
function pct(v,t){return (100*v/t)+'%'}
C.pecas.sort((a,b)=>a.z-b.z).forEach(p=>{
  const d=document.createElement(p.tipo==='botao'?'button':'div');
  d.className='peca '+p.tipo+(p.so_quando?' so-'+p.so_quando:''); d.id='p_'+p.id; d.style.zIndex=p.z;
  if(p.tipo==='botao'){d.style.all='unset';d.className='peca botao';d.style.position='absolute';d.style.zIndex=p.z;d.style.cursor='pointer';
    d.addEventListener('click',()=>acao(p.acao));}
  else if(p.acao){d.style.cursor='pointer';d.addEventListener('click',()=>acao(p.acao));}
  // (06/12) botão "transparente": área de clique invisível por cima do desenho (links e ícones do vídeo)
  if(p.transparente){d.style.background='transparent';d.style.color='transparent';d.style.cursor='pointer';d.setAttribute('aria-label',p.texto||p.id);
    d.addEventListener('focus',()=>d.style.outline='2px solid #fff8');d.addEventListener('blur',()=>d.style.outline='none');}
  else if(p.quadros.length){const im=document.createElement('img');im.alt='';im.src=p.quadros[0];d.appendChild(im);imgs[p.id]=im;
    p.quadros.forEach(s=>{const x=new Image();x.src=s;});}
  else if(p.tipo==='texto'||(p.tipo==='botao'&&p.texto)){d.textContent=p.texto;d.style.color=p.cor;d.style.fontWeight=p.peso;
    d.style.fontFamily=(p.fonte?'"'+p.fonte+'",':'')+'system-ui,sans-serif';d.style.fontSize=(100*p.tamanho/C.W)+'cqw';}
  else if(p.tipo==='forma'){d.style.background=p.cor||'transparent';if(p.borda)d.style.border=p.borda;if(p.forma==='circulo'||p.forma==='elipse')d.style.borderRadius='50%';}
  // gatilho do Ocrota: auto (toca sozinho), clique (começa no clique), hover (toca com o mouse em cima)
  if(p.gatilho==='clique'){d.style.cursor='pointer';d.addEventListener('click',()=>{if(!p.acao)ir(p.id,0);});}
  if(p.gatilho==='hover'){d.addEventListener('pointerenter',()=>tocar(p.id,true));d.addEventListener('pointerleave',()=>tocar(p.id,false));}
  palco.appendChild(d); els[p.id]=d;
});
// relógio de cada peça com gatilho (auto usa o relógio geral)
const LOC={};
function agora(){return performance.now()/1000;}
function tempoLocal(id){const L=LOC[id];if(!L)return 0;return L.rodando?L.pos+(agora()-L.desde):L.pos;}
function ir(id,t){LOC[id]={pos:+t||0,desde:agora(),rodando:true};}
function tocar(id,on){const L=LOC[id]||{pos:0,desde:agora(),rodando:false};if(on&&!L.rodando){L.desde=agora();L.rodando=true;}
  else if(!on&&L.rodando){L.pos=L.pos+(agora()-L.desde);L.rodando=false;}LOC[id]=L;}
function acao(a){a=a||'';if(a.startsWith('link:'))location.hash=a.slice(5);
  const m=a.match(/^sprite:([^:]+):ir:([0-9.]+)$/);if(m)ir(m[1],parseFloat(m[2]));
  const n=a.match(/^liga:(.+)$/);if(n)ligar(n[1]);}
function ligar(v){const r=document.documentElement,on=getComputedStyle(r).getPropertyValue(v||'--on').trim()==='1';r.style.setProperty(v||'--on',on?'0':'1');document.body.classList.toggle('ligado',!on);}
const sua={linear:x=>x,'ease-in-out':x=>x<.5?2*x*x:1-Math.pow(-2*x+2,2)/2,steps:x=>0};
function estado(p,t){
  const c=p.caixa, a=p.aj; let x=c[0],y=c[1],e=1,r=0,o=1;
  const tr=p.trajeto, tl=t-a.dt;
  if(tr.length){
    if(tl<=tr[0][0]){[ ,x,y,e,r,o]=tr[0];}
    else if(tl>=tr[tr.length-1][0]){[ ,x,y,e,r,o]=tr[tr.length-1];}
    else for(let i=0;i<tr.length-1;i++){const A=tr[i],B=tr[i+1];if(tl>=A[0]&&tl<=B[0]){const f=(sua[p.suave]||sua.linear)((tl-A[0])/Math.max(1e-9,B[0]-A[0]));
      x=A[1]+(B[1]-A[1])*f;y=A[2]+(B[2]-A[2])*f;e=A[3]+(B[3]-A[3])*f;r=A[4]+(B[4]-A[4])*f;o=A[5]+(B[5]-A[5])*f;break;}}
  }
  if(p.aparece&&(t<p.aparece[0]||t>p.aparece[1]))o=0;
  return {x:x+a.dx,y:y+a.dy,w:c[2],h:c[3],e:e*a.fator,r:r+a.rotacao,o:o};
}
function desenhar(t){
  const T=C.duracao>0?(C.laco?t%C.duracao:Math.min(t,C.duracao)):t;
  C.pecas.forEach(p=>{if(p.tipo==='corda')return;
    let Tp=T; if(p.gatilho&&p.gatilho!=='auto'&&!(parado!==null&&!gatilhosNaCaptura)){Tp=tempoLocal(p.id);if(C.duracao>0&&C.laco)Tp=Tp%C.duracao;}
    const s=estado(p,Tp),d=els[p.id];
    d.style.left=pct(s.x,C.W);d.style.top=pct(s.y,C.H);d.style.width=pct(s.w,C.W);d.style.height=pct(s.h,C.H);
    d.style.opacity=s.o;d.style.transform='scale('+s.e+') rotate('+s.r+'deg)';
    if(imgs[p.id]&&p.quadros.length>1){const k=Math.floor(Math.max(0,Tp-p.aj.dt)*p.fps)%p.quadros.length;const src=p.quadros[k];if(imgs[p.id].getAttribute('src')!==src)imgs[p.id].src=src;}
  });
}
let t0=performance.now(), parado=null, gatilhosNaCaptura=false;
// CORDA com mola (puxa em qualquer direção, volta balançando; puxão forte liga/desliga a variável do site, ex. --on)
const cordas=C.pecas.filter(p=>p.tipo==='corda'&&p.ancora&&p.comprimento);
if(cordas.length){
  const NS='http://www.w3.org/2000/svg',sv=document.createElementNS(NS,'svg');sv.setAttribute('viewBox','0 0 '+C.W+' '+C.H);
  sv.style.cssText='position:absolute;inset:0;width:100%;height:100%;overflow:visible;pointer-events:none;z-index:999';palco.appendChild(sv);
  cordas.forEach(p=>{const A=p.ancora,R=[A[0],A[1]+p.comprimento],st={x:R[0],y:R[1],vx:0,vy:0,arr:false,liberado:true};
    const ln=document.createElementNS(NS,'path');ln.setAttribute('fill','none');ln.setAttribute('stroke',p.cor||'#ddd');ln.setAttribute('stroke-width',p.espessura);ln.setAttribute('stroke-linecap','round');
    const pu=document.createElementNS(NS,'circle');const pr=(p.puxador&&p.puxador.raio)||Math.max(6,p.espessura*3);pu.setAttribute('r',pr);
    pu.setAttribute('fill',(p.puxador&&p.puxador.cor)||p.cor||'#ddd');pu.style.cssText='pointer-events:auto;cursor:grab;touch-action:none';
    // área de pegar maior que o puxador (dedo/mouse), invisível
    const pega=document.createElementNS(NS,'circle');pega.setAttribute('r',Math.max(pr*3,14));pega.setAttribute('fill','transparent');
    pega.style.cssText='pointer-events:auto;cursor:grab;touch-action:none';
    sv.appendChild(ln);sv.appendChild(pu);sv.appendChild(pega);
    const k=(p.mola&&p.mola.k)||180,c=(p.mola&&p.mola.amortece)||9,lim=(p.limiar||0.35)*p.comprimento;
    function ptSvg(e){const r=sv.getBoundingClientRect();return [(e.clientX-r.left)*C.W/r.width,(e.clientY-r.top)*C.H/r.height];}
    pega.addEventListener('pointerdown',e=>{st.arr=true;pega.setPointerCapture(e.pointerId);pega.style.cursor='grabbing';});
    pega.addEventListener('pointermove',e=>{if(!st.arr)return;const q=ptSvg(e);st.x=q[0];st.y=q[1];st.vx=0;st.vy=0;
      if(st.liberado&&Math.hypot(st.x-R[0],st.y-R[1])>lim){st.liberado=false;ligar(p.liga||'--on');}});
    pega.addEventListener('pointerup',()=>{st.arr=false;st.liberado=true;pega.style.cursor='grab';});
    let ult=performance.now();
    (function passo(){const n=performance.now(),dt=Math.min(.033,(n-ult)/1000);ult=n;
      if(!st.arr){const ax=-k*(st.x-R[0])-c*st.vx,ay=-k*(st.y-R[1])-c*st.vy;st.vx+=ax*dt;st.vy+=ay*dt;st.x+=st.vx*dt;st.y+=st.vy*dt;}
      const mx=(A[0]+st.x)/2+(st.x-R[0])*.25,my=(A[1]+st.y)/2;
      ln.setAttribute('d','M'+A[0]+' '+A[1]+' Q'+mx+' '+my+' '+st.x+' '+(st.y-pr));
      if(p.cor_ligado)ln.setAttribute('stroke',document.body.classList.contains('ligado')?p.cor_ligado:(p.cor||'#ddd'));pu.setAttribute('cx',st.x);pu.setAttribute('cy',st.y);pega.setAttribute('cx',st.x);pega.setAttribute('cy',st.y);
      requestAnimationFrame(passo);})();
  });
}
function laco(){if(parado===null)desenhar((performance.now()-t0)/1000);requestAnimationFrame(laco);}
window.CIS_RELOGIO={pronto:false,parar:async function(t,op){parado=t;gatilhosNaCaptura=!!(op&&op.gatilhos);desenhar(t);
  await Promise.all(Object.values(imgs).map(im=>im.complete?0:new Promise(r=>{im.onload=im.onerror=r;})));},
  soltar:function(){parado=null;t0=performance.now();}};
Promise.all([...document.images].map(im=>im.complete?0:new Promise(r=>{im.onload=im.onerror=r;}))).then(()=>{window.CIS_RELOGIO.pronto=true;});
requestAnimationFrame(laco);
})();
</script></body></html>"""


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return
    cmd, pasta = sys.argv[1], sys.argv[2]
    if cmd == "montar":
        montar(pasta)
    elif cmd == "ajustar":
        ajustar(pasta)
    elif cmd == "capturar":
        fps = float(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else 10.0
        print("capturas:", capturar(pasta, fps))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
