"""Correspondência conservadora de controles DOM para a auditoria do CIS."""
import re
import unicodedata
from collections import Counter
from comparar_capturas import geometria
from calibrar_cores import PROPS
from calibrar_conjunto import MAX_CONTROLES


def rotulo(v):
    if not isinstance(v,str):
        return ""
    return " ".join(unicodedata.normalize("NFKC",v).casefold().split())[:160]


def chave(e):
    return (e.get("papel"),rotulo(e.get("texto")))


def parear(originais,reconstruidos,limite=MAX_CONTROLES):
    """Rótulo e papel únicos dos dois lados + IoU mínimo. Ambiguidade é recusada."""
    limite=max(0,min(MAX_CONTROLES,int(limite)))
    originais=list(originais)[:500]
    reconstruidos=list(reconstruidos)[:500]
    co=Counter(chave(e) for e in originais)
    cr=Counter(chave(e) for e in reconstruidos)
    unicos={chave(e):e for e in reconstruidos if cr[chave(e)]==1}
    ids=Counter(e.get("id") for e in reconstruidos)
    aceitos=[]; recusados=[]
    for o in originais:
        k=chave(o)
        motivo=None
        r=unicos.get(k)
        if not k[1] or k[0] not in ("botao","campo"):
            motivo="rotulo_ou_papel_insuficiente"
        elif co[k]!=1 or cr[k]>1:
            motivo="rotulo_ambiguo"
        elif not r:
            motivo="sem_correspondente"
        elif not isinstance(r.get("id"),str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}",r["id"]) or ids[r["id"]]!=1:
            motivo="id_invalido_ou_repetido"
        else:
            g=geometria(o.get("caixa"),r.get("caixa"))
            if g.get("estado")!="medido" or g["iou"]<.5:
                motivo="geometria_insuficiente"
            else:
                aceitos.append({"id":r["id"],"texto":o["texto"],"papel":k[0],
                    "seletor":'#'+r["id"]+" "+("button" if k[0]=="botao" else "input"),
                    "caixa_original":o["caixa"],"css_original":o.get("css",{}),
                    "iou":g["iou"],"natureza":"correspondencia_dom_conservadora"})
        if motivo:
            recusados.append({"texto":o.get("texto",""),"motivo":motivo})
    # Prioriza os controles com divergência geométrica mais evidente.
    aceitos.sort(key=lambda e:(e["iou"],e["id"]))
    return {"controles":aceitos[:limite],"excedentes":max(0,len(aceitos)-limite),
            "recusados":recusados,"natureza":"rotulo_papel_unicos_e_iou"}


def coletar(pagina,reconstruido=False):
    """Lê controles visíveis dentro do viewport; não lê valores de formulários."""
    return pagina.evaluate("""({reconstruido,props})=>{
      const sel=reconstruido?'.palco .el button,.palco .el input':'button,input';
      const out=[];
      for(const e of document.querySelectorAll(sel)){
        if(out.length>=500)break;
        const s=getComputedStyle(e),r=e.getBoundingClientRect();
        if(!e.getClientRects().length||s.visibility==='hidden'||s.display==='none'||
          r.width<=0||r.height<=0||r.left<0||r.top<0||r.right>innerWidth||r.bottom>innerHeight)continue;
        const tipo=(e.getAttribute('type')||'text').toLowerCase();
        if(e.tagName==='INPUT'&&!['text','email','password','tel','search','url'].includes(tipo))continue;
        const p=e.closest('.el');
        const texto=e.getAttribute('aria-label')||(e.tagName==='INPUT'?
          (e.labels?Array.from(e.labels).map(l=>l.innerText).join(' '):'')||e.placeholder:
          e.innerText)||'';
        out.push({id:reconstruido&&p?p.id:null,papel:e.tagName==='BUTTON'?'botao':'campo',
          texto:texto.trim().slice(0,160),caixa:{x:r.x,y:r.y,width:r.width,height:r.height},
          css:Object.fromEntries(props.map(k=>[k,s.getPropertyValue(k)]))});
      }
      return out;
    }""",{"reconstruido":reconstruido,"props":list(PROPS)})
