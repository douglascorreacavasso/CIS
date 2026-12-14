"""Reconstrução restrita de propriedades visuais medidas pelo navegador.
Não transfere CSS arbitrário, URLs, seletores, scripts ou efeitos de hover.
"""
import re
import math

# Valores computados do Chromium/Edge. Apenas funções visuais conhecidas,
# sem escapes, comentários, aspas, ponto e vírgula, URLs ou propriedades.
FUNCOES = {"rgb","rgba","hsl","hsla","linear-gradient","radial-gradient",
           "repeating-linear-gradient","repeating-radial-gradient","blur","saturate",
           "brightness","contrast","grayscale","opacity","hue-rotate"}
PALAVRAS = {"none","transparent","inset","to","top","bottom","left","right",
            "center","circle","ellipse","closest-side","closest-corner",
            "farthest-side","farthest-corner","at","red","blue","green","black",
            "white","yellow","orange","purple","gray","grey","pink"}
UNIDADES = {"px","deg","turn","rad","grad","em","rem","vw","vh"}


def seguro(v):
    if not isinstance(v,str) or not v or len(v)>1200:
        return None
    v=v.strip().lower()
    if not re.fullmatch(r"[a-z0-9 .,%()#/+\-]+",v):
        return None
    if v.count("(")!=v.count(")"):
        return None
    if any(w not in FUNCOES for w in re.findall(r"([a-z][a-z-]*)\(",v)):
        return None
    sem_hex=re.sub(r"#[0-9a-f]{3,8}\b","",v)
    palavras=re.findall(r"[a-z][a-z-]*",sem_hex)
    if any(w not in FUNCOES | PALAVRAS | UNIDADES for w in palavras):
        return None
    return v


def estilo(el, W):
    """Apenas elementos efetivamente medidos, sem substituir ajustes manuais.
    Dimensões CSS em px são convertidas em cqw na largura original."""
    if not el.get("do_site") or el.get("estilo_dom_desativado") or el.get("efeito_aprendido") or el.get("fxo"):
        return ""
    if not isinstance(W,(int,float)) or not math.isfinite(W) or W<=0:
        return ""
    st=el.get("estilo_site") or {}
    def escala(v):
        return re.sub(r"(-?\d+(?:\.\d+)?)px\b", lambda m: "%.4fcqw"%(float(m[1])*100/W),v)
    out=[]
    def add(prop,chave,valid=lambda v:True,dimensionar=False):
        v=seguro(st.get(chave))
        if v is not None and valid(v):
            out.append(prop+":"+(escala(v) if dimensionar else v))
    cor=lambda v: v=="transparent" or v.startswith(("rgb(","rgba(","hsl(","hsla(","#")) or v in PALAVRAS-{"none","inset"}
    add("background-color","fundo",cor)
    add("background-image","imagem_fundo",lambda v:v=="none" or "gradient(" in v,True)
    add("color","cor",cor)
    add("--t","cor",cor)
    add("border-radius","raio",lambda v:bool(re.fullmatch(r"[0-9. %/px]+",v)),True)
    add("border-width","borda_largura",lambda v:bool(re.fullmatch(r"[0-9. px]+",v)),True)
    add("border-color","borda_cor",cor)
    borda=st.get("borda_estilo")
    if borda in ("none","solid","dashed","dotted","double"):
        out.append("border-style:"+borda)
    add("box-shadow","sombra",dimensionar=True)
    add("--sombra","sombra",dimensionar=True)
    add("backdrop-filter","filtro_fundo",dimensionar=True)
    try:
        o=float(st.get("opacidade"))
        if math.isfinite(o) and 0<=o<=1:
            out.append("opacity:%.4f"%o)
    except (TypeError,ValueError):
        pass
    return ";".join(out)
