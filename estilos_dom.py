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
    if el.get("tipo") in ("botao","botao_icone","campo"):
        # Fonte local ou genérica: não copiar URLs nem carregar fontes externas.
        fonte=st.get("fonte")
        if isinstance(fonte,str) and re.fullmatch(r"[A-Za-z0-9 _-]{1,80}",fonte.strip()):
            nome=fonte.strip()
            genericas={"serif","sans-serif","monospace","system-ui","cursive","fantasy"}
            out.append("font-family:"+ (nome if nome.lower() in genericas else nome+",sans-serif"))
        try:
            tam=float(st.get("tam"))
            if math.isfinite(tam) and 4<=tam<=240:
                valor="%.4fcqw"%(tam*100/W)
                out.extend(["font-size:"+valor,"--fs:"+valor,"--cis-tipografia-medida:1"])
        except (ValueError,TypeError):
            pass
        out.append("--cis-margem-rotulo:0")
        # Padding computado tem 1–4 valores em px. Preserva os quatro lados,
        # inclusive zero, sem copiar calc(), variáveis ou CSS arbitrário.
        pad=st.get("padding")
        if isinstance(pad,str):
            valores=pad.split()
            if 1<=len(valores)<=4 and all(re.fullmatch(r"\d+(?:\.\d+)?px",v) and float(v[:-2])<=500 for v in valores):
                out.append("padding:"+escala(pad))
        if el.get("tipo") in ("botao","botao_icone"):
            gap=st.get("espaco_flex")
            if isinstance(gap,str) and re.fullmatch(r"\d+(?:\.\d+)?px",gap) and float(gap[:-2])<=300:
                out.append("gap:"+escala(gap))
            display=st.get("display")
            just=st.get("alinhamento_flex")
            vert=st.get("alinhamento_vertical")
            if display in ("flex","inline-flex"):
                if just in ("flex-start","flex-end","start","end","center","space-between","space-around","space-evenly"):
                    out.append("justify-content:"+just)
                if vert in ("flex-start","flex-end","start","end","center","baseline","stretch"):
                    out.append("align-items:"+vert)
            else:
                alinh=st.get("alinhamento")
                if alinh in ("left","start","right","end","center"):
                    out.append("justify-content:"+{"left":"flex-start","start":"flex-start","right":"flex-end","end":"flex-end","center":"center"}[alinh])
            quebra=st.get("quebra_texto")
            if quebra in ("normal","nowrap","pre-wrap","pre-line","break-spaces"):
                out.extend(["white-space:"+quebra,"--cis-quebra:"+quebra,
                            "--cis-flex-rotulo:"+("0 1 auto" if quebra!="nowrap" else "none")])
        peso=str(st.get("peso_fonte") or "")
        if re.fullmatch(r"[1-9][0-9]{0,2}|1000",peso):
            out.extend(["font-weight:"+peso,"--cis-peso:"+peso])
        for prop,chave,permitidos in (
            ("font-style","estilo_fonte",("normal","italic","oblique")),
            ("text-align","alinhamento",("left","right","center","start","end","justify")),
            ("text-transform","transformacao_texto",("none","uppercase","lowercase","capitalize"))):
            v=st.get(chave)
            if isinstance(v,str) and v in permitidos:
                out.append(prop+":"+v)
        for prop,chave in (("letter-spacing","espacamento_letra"),("line-height","altura_linha")):
            v=st.get(chave)
            if isinstance(v,str) and (v=="normal" or re.fullmatch(r"-?\d+(?:\.\d+)?px",v)):
                if v=="normal" or abs(float(v[:-2]))<=300:
                    out.append(prop+":"+escala(v))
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
