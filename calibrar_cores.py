"""Calibração visual experimental, usando apenas valores CSS medidos.

Não copia código do site original, não grava HTML nem altera o projeto.
As alternativas são renderizadas e avaliadas uma a uma.
"""
import math
import re
from pathlib import Path
from estilos_dom import seguro
from comparar_capturas import avaliar_candidato, geometria

GRUPOS={
    "fundo":("background-color","background-image"),
    "texto":("color",),
    "borda":("border-top-color","border-right-color","border-bottom-color","border-left-color"),
    "sombra":("box-shadow",),
    "transparencia":("opacity",),
}
PROPS=tuple(p for grupo in GRUPOS.values() for p in grupo)


def valor_seguro(prop,v):
    if prop not in PROPS or not isinstance(v,str):
        return None
    v=seguro(v)
    if v is None:
        return None
    if prop=="opacity":
        try:
            n=float(v)
            return v if math.isfinite(n) and 0<=n<=1 else None
        except ValueError:
            return None
    if prop=="background-image":
        return v if v=="none" or re.match(r"^(?:repeating-)?(?:linear|radial)-gradient\(",v) else None
    if prop=="box-shadow":
        return v
    return v if v=="transparent" or re.fullmatch(r"#[0-9a-f]{3,8}",v) or re.match(r"^(?:rgb|rgba|hsl|hsla)\(",v) else None


def propostas(original, atual):
    """Gera até cinco grupos individuais e um combinado, sem duplicatas."""
    if not isinstance(original,dict) or not isinstance(atual,dict):
        return []
    op=[]
    tudo={}
    for nome,props in GRUPOS.items():
        vals={}
        for p in props:
            v=valor_seguro(p,original.get(p))
            if v is not None and v!=valor_seguro(p,atual.get(p)):
                vals[p]=v
        if vals:
            op.append({"nome":nome,"css":vals})
            tudo.update(vals)
    if len(op)>1:
        op.append({"nome":"combinado","css":tudo})
    return op


def medir(alvo):
    return alvo.evaluate("(e,props)=>{const s=getComputedStyle(e);return Object.fromEntries(props.map(p=>[p,s.getPropertyValue(p)]));}",list(PROPS))


def ensaiar(pagina,seletor,estilo_original,referencia,pasta):
    """Testa alternativas em auditoria e restaura o atributo style em finally.

    CSS de borda não muda espessura; nenhum ajuste geométrico é autorizado.
    """
    pasta=Path(pasta);pasta.mkdir(parents=True,exist_ok=True)
    alvo=pagina.locator(seletor)
    alvo.wait_for(state="visible")
    if alvo.count()!=1 or not pagina.locator("body.cis-auditoria").count():
        raise ValueError("Ensaio exige um controle único em auditoria.")
    estado=alvo.get_attribute("style")
    caixa=alvo.bounding_box()
    antes=medir(alvo)
    base=pasta/"base.png"
    pagina.screenshot(path=str(base),animations="disabled")
    tentativas=[]
    def restaurar():
        alvo.evaluate("(e,s)=>{if(s===null)e.removeAttribute('style');else e.setAttribute('style',s);}",estado)
    try:
        for q in propostas(estilo_original,antes):
            restaurar()
            alvo.evaluate("(e,v)=>{for(const [p,x] of Object.entries(v))e.style.setProperty(p,x,'important');}",q["css"])
            arq=pasta/(q["nome"]+".png")
            pagina.screenshot(path=str(arq),animations="disabled")
            met=avaliar_candidato(referencia,base,arq)
            geo=geometria(caixa,alvo.bounding_box())
            preservou=geo.get("estado")=="medido" and all(abs(v)<.5 for v in geo["deslocamento_xy_px"]+geo["variacao_wh_px"])
            tentativas.append(dict(q,arquivo=arq.name,comparacao=met,geometria_preservada=preservou,
                candidato=preservou and met["candidato_visual"]))
    finally:
        restaurar()
    melhores=sorted((t for t in tentativas if t["candidato"]),key=lambda t:-t["comparacao"]["ganho_mae"])
    return {"estado":"ensaiado","tentativas":tentativas,
            "melhor":melhores[0]["nome"] if melhores else None,
            "aplicado":False,"homologado":False}
