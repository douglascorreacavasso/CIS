"""Ensaio conjunto de geometria e acabamento, com restauração transacional.

Os controles correspondentes devem ser informados explicitamente. Não há
inferência de correspondência, nem gravação permanente do projeto.
"""
from pathlib import Path
from comparar_capturas import geometria, avaliar_candidato
from calibrar_geometria import propostas as prop_geo
from calibrar_cores import propostas as prop_css, medir

MAX_CONTROLES=6


def planejar(estados):
    if not isinstance(estados,list) or len(estados)>MAX_CONTROLES:
        raise ValueError("Informe até seis controles correspondentes.")
    candidatos=[]
    conjunto=[]
    for i,e in enumerate(estados):
        g=prop_geo(e["original"],e["atual"])
        c=prop_css(e.get("css_original"),e.get("css_atual"))
        delta=g[-1]["delta_px"] if g else None
        css=c[-1]["css"] if c else {}
        if delta:
            candidatos.append({"nome":f"c{i+1}-geometria","ajustes":[{"indice":i,"delta_px":delta,"css":{}}]})
        if css:
            candidatos.append({"nome":f"c{i+1}-cores","ajustes":[{"indice":i,"delta_px":None,"css":css}]})
        if delta or css:
            ajuste={"indice":i,"delta_px":delta,"css":css}
            conjunto.append(ajuste)
            if delta and css:
                candidatos.append({"nome":f"c{i+1}-combinado","ajustes":[ajuste]})
    if len(conjunto)>1:
        candidatos.append({"nome":"todos-combinados","ajustes":conjunto})
    return candidatos


def ensaiar(pagina, controles, referencia, pasta):
    if not isinstance(controles,list) or not 1<=len(controles)<=MAX_CONTROLES:
        raise ValueError("Informe de um a seis controles.")
    if not pagina.locator("body.cis-auditoria").count():
        raise ValueError("Ative cis_auditoria=1.")
    pasta=Path(pasta);pasta.mkdir(parents=True,exist_ok=True)
    alvos=[]
    estados=[]
    # Os handles são usados somente para verificar identidade/ancestralidade.
    handles=[]
    for c in controles:
        a=pagina.locator(c["seletor"])
        if a.count()!=1:
            raise ValueError("Cada seletor deve identificar exatamente um controle.")
        a.wait_for(state="visible")
        h=a.element_handle()
        for anterior in handles:
            if h.evaluate("""(e,o)=>{const p=e.closest('.el'),q=o.closest('.el');
              return !p||!q||p===q||p.contains(q)||q.contains(p);}""",anterior):
                raise ValueError("Contêineres compartilhados ou aninhados não são calibráveis em conjunto.")
        handles.append(h)
        st=a.evaluate("""e=>{const p=e.closest('.el'),s=p&&getComputedStyle(p);
          if(!p||s.position!=='absolute')return null;
          const v=[s.left,s.top,s.width,s.height].map(parseFloat);
          return v.every(Number.isFinite)?{base:v,pai:p.getAttribute('style'),filho:e.getAttribute('style')}:null;}""")
        if st is None:
            raise ValueError("Controle sem contêiner absoluto calibrável.")
        caixa=a.bounding_box()
        if geometria(c["caixa_original"],caixa)["estado"]!="medido":
            raise ValueError("Caixa correspondente inválida.")
        estados.append(dict(st,original=c["caixa_original"],atual=caixa,
                            css_original=c.get("css_original",{}),css_atual=medir(a)))
        alvos.append(a)
    plano=planejar(estados)
    base=pasta/"base.png"
    pagina.screenshot(path=str(base),animations="disabled")
    tentativas=[]
    def restaurar():
        for a,e in zip(alvos,estados):
            a.evaluate("""(e,s)=>{const p=e.closest('.el');
              for(const [n,v] of [[p,s.pai],[e,s.filho]]) {
                if(v===null)n.removeAttribute('style');else n.setAttribute('style',v);
              }}""",{"pai":e["pai"],"filho":e["filho"]})
    try:
        for q in plano:
            restaurar()
            invalido=False
            for ajuste in q["ajustes"]:
                i=ajuste["indice"]
                delta=ajuste["delta_px"]
                v=[a+b for a,b in zip(estados[i]["base"],delta)] if delta else None
                if v and min(v[2:])<2:
                    invalido=True
                    break
                alvos[i].evaluate("""(e,d)=>{const p=e.closest('.el');
                  if(d.v)['left','top','width','height'].forEach((k,i)=>p.style.setProperty(k,d.v[i]+'px','important'));
                  for(const [k,v] of Object.entries(d.css))e.style.setProperty(k,v,'important');
                }""",{"v":v,"css":ajuste["css"]})
            if invalido:
                continue
            arq=pasta/(q["nome"]+".png")
            pagina.screenshot(path=str(arq),animations="disabled")
            met=avaliar_candidato(referencia,base,arq)
            geos=[]
            ok=True
            indices_geo={a["indice"] for a in q["ajustes"] if a["delta_px"]}
            for i,(a,e) in enumerate(zip(alvos,estados)):
                atual=a.bounding_box()
                g=geometria(e["original"],atual)
                inicial=geometria(e["original"],e["atual"])
                mov=geometria(e["atual"],atual)
                preservado=(mov.get("estado")=="medido" and all(abs(v)<.5 for v in
                            mov["deslocamento_xy_px"]+mov["variacao_wh_px"]))
                aceito=(g.get("estado")=="medido" and g["iou"]>=inicial["iou"]
                        and (i in indices_geo or preservado))
                geos.append({"indice":i,"antes":inicial,"depois":g,"aceito":aceito})
                ok=ok and aceito
            tentativas.append(dict(q,arquivo=arq.name,comparacao=met,geometrias=geos,
                                  candidato=ok and met["candidato_visual"]))
    finally:
        restaurar()
    melhores=sorted((t for t in tentativas if t["candidato"]),
                    key=lambda t:-t["comparacao"]["ganho_mae"])
    return {"estado":"ensaiado","controles":len(alvos),"tentativas":tentativas,
            "melhor":melhores[0]["nome"] if melhores else None,
            "aplicado":False,"homologado":False}
