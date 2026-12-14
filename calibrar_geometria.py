"""Ensaio reversível de correções geométricas em controles correspondentes.

Usa uma página Playwright já aberta no modo de auditoria, sem gravar HTML,
sem alterar o projeto e sem substituir automaticamente a versão publicada.
"""
import math
from pathlib import Path
from comparar_capturas import geometria, avaliar_candidato


def propostas(original, atual, limite_px=32):
    d=geometria(original,atual)
    if d["estado"]!="medido":
        return []
    if not isinstance(limite_px,(int,float)) or not math.isfinite(limite_px) or limite_px<=0:
        return []
    delta=[-v for v in d["deslocamento_xy_px"]+d["variacao_wh_px"]]
    # Não tenta corrigir incompatibilidades grandes de escala ou identificação.
    if max(map(abs,delta))>limite_px or max(map(abs,delta))<.5:
        return []
    if d["iou"]<.5:
        return []
    pos=[delta[0],delta[1],0,0]
    dim=[0,0,delta[2],delta[3]]
    op=[]
    for nome,v in (("posicao",pos),("dimensoes",dim),("combinado",delta)):
        if max(map(abs,v))<.5 or any(v==q["delta_px"] for q in op):
            continue
        op.append({"nome":nome,"delta_px":v})
    return op


def ensaiar(pagina, seletor, caixa_original, referencia, pasta):
    """Ensaia até três alternativas reais e restaura o estilo mesmo em erro.

    A geometria é medida no controle; a correção temporária é aplicada ao
    seu contêiner absoluto .el. A página não pode estar sob zoom/crop.
    """
    pasta=Path(pasta);pasta.mkdir(parents=True,exist_ok=True)
    alvo=pagina.locator(seletor)
    alvo.wait_for(state="visible")
    if alvo.count()!=1:
        raise ValueError("O ensaio exige exatamente um controle correspondente.")
    if not pagina.locator("body.cis-auditoria").count():
        raise ValueError("Ative cis_auditoria=1 antes do ensaio.")
    estado=alvo.evaluate("""e=>{const p=e.closest('.el'),s=p&&getComputedStyle(p);
      if(!p||!s||s.position!=='absolute')return null;
      const v=[s.left,s.top,s.width,s.height].map(parseFloat);
      if(!v.every(Number.isFinite))return null;
      return {estilo:p.getAttribute('style'),base:v};}""")
    if estado is None:
        return {"estado":"controle_nao_calibravel","tentativas":[],"aplicado":False}
    antes=alvo.bounding_box()
    base=pasta/"base.png"
    pagina.screenshot(path=str(base),animations="disabled")
    tentativas=[]
    try:
        for q in propostas(caixa_original,antes):
            v=[a+b for a,b in zip(estado["base"],q["delta_px"])]
            if min(v[2:])<2:
                continue
            alvo.evaluate("""(e,v)=>{const p=e.closest('.el');
              ['left','top','width','height'].forEach((k,i)=>p.style.setProperty(k,v[i]+'px','important'));}""",v)
            arquivo=pasta/(q["nome"]+".png")
            pagina.screenshot(path=str(arquivo),animations="disabled")
            met=avaliar_candidato(referencia,base,arquivo)
            geo=geometria(caixa_original,alvo.bounding_box())
            tentativas.append(dict(q,arquivo=arquivo.name,comparacao=met,geometria=geo,
                candidato=met["candidato_visual"] and geo["estado"]=="medido"
                    and geo["iou"]>=geometria(caixa_original,antes)["iou"]))
    finally:
        alvo.evaluate("""(e,s)=>{const p=e.closest('.el');
          if(s===null)p.removeAttribute('style');else p.setAttribute('style',s);}""",estado["estilo"])
    melhores=[t for t in tentativas if t["candidato"]]
    melhores.sort(key=lambda t:(-t["comparacao"]["ganho_mae"],-t["geometria"]["iou"]))
    return {"estado":"ensaiado","geometria_base":geometria(caixa_original,antes),
            "tentativas":tentativas,"melhor":melhores[0]["nome"] if melhores else None,
            "aplicado":False,"homologado":False}
