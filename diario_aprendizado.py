# -*- coding: utf-8 -*-
"""Registro de TUDO que o CIS aprende (12/11, Douglas) + a "rede" de fórmulas, regras e receitas.

· aprendizado/registro/AAAA-MM-DD.jsonl: cada análise, geração, correção e importação vira uma linha (estilo da
  imagem, o que a pessoa marcou, os valores que ela escolheu). Fica só a ÚLTIMA SEMANA: o dia mais velho sai quando
  um dia novo entra.
· aprendizado/rede_cis.json: antes de sair, cada linha já foi digerida na REDE (organizada como a do Nerael, mas
  separada dela, para usar depois no projeto maior): nós por área (estilo, opções, percurso, órbita, vento,
  componentes, paletas...) com FÓRMULAS (valor típico = média ± desvio, mín/máx), contagens de escolhas,
  LIGAÇÕES (o que aparece junto, com peso), REGRAS ("SE imagem escura ENTÃO fundo 100%", com confiança) e
  RECEITAS (combinações de ferramentas que a pessoa usa juntas).
Os dados de treino (o registro) só saem depois de digeridos; a rede (o aprendido) fica.
"""
import json
import math
import os
import threading
import time

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aprendizado")
REG = os.path.join(PASTA, "registro")
REDE = os.path.join(PASTA, "rede_cis.json")
DIAS = 7
_trava = threading.Lock()


def estilo_da_imagem(img):
    """Poucas medidas do 'jeito' da imagem (o suficiente para regras)."""
    try:
        import cv2
        import numpy as np
        f = 160.0 / max(img.shape[:2])
        sm = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else img
        hsv = cv2.cvtColor(sm[..., :3], cv2.COLOR_BGR2HSV).reshape(-1, 3).astype(np.float32)
        v, s = hsv[:, 2] / 255, hsv[:, 1] / 255
        sat = s > .25
        tons = ["vermelho", "laranja", "amarelo", "verde", "ciano", "azul", "roxo", "rosa"]
        if sat.sum() > 20:
            hh = hsv[sat, 0] * 2
            hist = np.histogram(hh, bins=8, range=(0, 360), weights=s[sat] * v[sat])[0]
            tom = tons[int(np.argmax(hist))]
        else:
            tom = "neutro"
        b = float(cv2.cvtColor(sm[..., :3], cv2.COLOR_BGR2GRAY).mean() / 255.0)     # luz de verdade (o neon no escuro não conta como claro)
        return dict(brilho=round(b, 3), saturacao=round(float(s.mean()), 3), escura="sim" if b < .38 else "nao", tom=tom,
                    formato="deitada" if img.shape[1] > img.shape[0] * 1.15 else ("em_pe" if img.shape[0] > img.shape[1] * 1.15 else "quadrada"))
    except Exception:
        return {}


def caracteristicas(evento, dados):
    """Linha do registro → (categóricas {nó: valor}, numéricas {nó: número}, receita)."""
    cat, num = {}, {}
    est = dados.get("estilo") or {}
    for k in ("escura", "tom", "formato"):
        if est.get(k):
            cat["estilo/" + k] = est[k]
    for k in ("brilho", "saturacao"):
        if est.get(k) is not None:
            num["estilo/" + k] = est[k]
    op = dados.get("opcoes") or {}
    for k in ("tela", "anim", "modo", "cel"):
        if op.get(k) not in (None, ""):
            cat["opcao/" + k] = str(op[k])
    fd = op.get("fundo") or {}
    if fd.get("modo"):
        cat["fundo/modo"] = fd["modo"]
    receita = []
    for e in dados.get("elementos") or []:
        t = e.get("tipo")
        if not t or e.get("ignorar"):
            continue
        if e.get("manual"):
            receita.append(t)
        if t == "percurso":
            if e.get("tempo_volta"):
                num["percurso/tempo_volta"] = float(e["tempo_volta"])
            if e.get("orbita"):
                o = e["orbita"]
                for k in ("k", "achatado", "ang"):
                    if o.get(k) is not None:
                        num["orbita/" + k] = float(o[k])
                cat["orbita/atras"] = str(o.get("atras") or "cima")
            if (e.get("luz") or {}).get("estilo"):
                cat["percurso/luz"] = e["luz"]["estilo"]
            if e.get("linha_img"):
                cat["percurso/linha_img"] = e["linha_img"]
        elif t == "vento":
            v = e.get("vento") or {}
            if v.get("estilo"):
                cat["vento/estilo"] = v["estilo"]
            for k in ("forca", "quantidade", "largura", "opacidade"):
                if isinstance(v.get(k), (int, float)):
                    num["vento/" + k] = float(v[k])
        elif t == "componente":
            c = e.get("comp") or {}
            cat["componente/tipo"] = c.get("tipo") or "?"
            if c.get("entrada"):
                cat["componente/entrada"] = c["entrada"]
            if c.get("reacao"):
                cat["componente/reacao"] = c["reacao"]
        elif t == "paleta":
            p = e.get("paleta") or {}
            cat["paleta/fonte"] = p.get("fonte") or "preset"
            if p.get("preset"):
                cat["paleta/preset"] = p["preset"]
            if p.get("padrao") and p["padrao"] != "nenhum":
                cat["paleta/padrao"] = p["padrao"]
        elif t in ("sumir", "nitido", "tirar_fundo"):
            if e.get("raio"):
                num["pincel/" + t + "_raio"] = float(e["raio"])
            if t == "tirar_fundo":
                cat["tirar_fundo/novo"] = e.get("novo") or "borrado"
                if e.get("inteligente"):
                    num["tirar_fundo/inteligente"] = float(e["inteligente"])
        elif t == "esfera":
            if e.get("aparencia"):
                cat["esfera/aparencia"] = e["aparencia"]
            if e.get("movimento") and e["movimento"] != "auto":
                cat["esfera/movimento"] = e["movimento"]
    for k, v in (dados.get("contagem") or {}).items():
        if isinstance(v, (int, float)):
            num["analise/" + k] = float(v)
    return cat, num, sorted(set(receita))


def _rede():
    try:
        with open(REDE, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return dict(versao="CIS-REDE v1", separada_do_nerael=True, nos={}, ligacoes={}, receitas={}, eventos={}, criada=time.strftime("%Y-%m-%d %H:%M"))


def _digerir(rede, evento, dados):
    cat, num, rec = caracteristicas(evento, dados)
    rede["eventos"][evento] = rede["eventos"].get(evento, 0) + 1
    nos = rede["nos"]
    for k, x in num.items():          # Welford: média e desvio sem guardar os valores
        n = nos.setdefault(k, dict(area=k.split("/")[0], tipo="numero", n=0, media=0.0, m2=0.0, min=x, max=x))
        n["n"] += 1
        d = x - n["media"]
        n["media"] += d / n["n"]
        n["m2"] += d * (x - n["media"])
        n["min"], n["max"] = min(n["min"], x), max(n["max"], x)
    for k, v in cat.items():
        n = nos.setdefault(k, dict(area=k.split("/")[0], tipo="escolha", n=0, valores={}))
        n["n"] += 1
        n["valores"][v] = n["valores"].get(v, 0) + 1
    itens = sorted("%s=%s" % kv for kv in cat.items())
    lg = rede["ligacoes"]
    for i in range(len(itens)):
        for j in range(i + 1, len(itens)):
            a, b = itens[i], itens[j]
            if a.split("=")[0].split("/")[0] == b.split("=")[0].split("/")[0] and not a.startswith("estilo"):
                continue
            k = a + " | " + b
            lg[k] = lg.get(k, 0) + 1
    for it in itens:                   # contagem de cada valor (para a confiança das regras)
        k = "#" + it
        lg[k] = lg.get(k, 0) + 1
    if len(rec) >= 2:
        k = " + ".join(rec)
        rede["receitas"][k] = rede["receitas"].get(k, 0) + 1
    if len(lg) > 6000:                 # poda: só as ligações mais fortes ficam (a rede não cresce sem fim)
        rede["ligacoes"] = dict(sorted(lg.items(), key=lambda kv: -kv[1])[:4000])


def resumo_rede(rede=None, max_regras=40):
    rede = rede or _rede()
    nos, lg = rede.get("nos", {}), rede.get("ligacoes", {})
    formulas = []
    for k, n in nos.items():
        if n.get("tipo") == "numero" and n["n"] >= 2:
            dp = math.sqrt(n["m2"] / max(1, n["n"] - 1))
            formulas.append(dict(no=k, formula="%s ≈ %.4g ± %.3g (de %.4g a %.4g, %d vezes)" % (k, n["media"], dp, n["min"], n["max"], n["n"]), n=n["n"]))
        elif n.get("tipo") == "escolha" and n["n"] >= 2:
            v, c = max(n["valores"].items(), key=lambda kv: kv[1])
            formulas.append(dict(no=k, formula="%s: mais escolhido = %s (%d de %d)" % (k, v, c, n["n"]), n=n["n"]))
    regras = []
    for k, c in lg.items():
        if k.startswith("#") or c < 3:
            continue
        a, b = k.split(" | ")
        for se, entao in ((a, b), (b, a)):
            if not se.startswith("estilo/") or entao.startswith("estilo/"):
                continue
            base = lg.get("#" + se, 0)
            conf = c / base if base else 0
            if conf >= .6:
                regras.append(dict(regra="SE %s ENTÃO %s" % (se.replace("=", " = "), entao.replace("=", " = ")), confianca=round(conf, 2), vezes=c))
    regras.sort(key=lambda r: (-r["confianca"], -r["vezes"]))
    receitas = [dict(receita=k, vezes=v) for k, v in sorted(rede.get("receitas", {}).items(), key=lambda kv: -kv[1])[:20]]
    fortes = [dict(ligacao=k, peso=v) for k, v in sorted(((k, v) for k, v in lg.items() if not k.startswith("#")), key=lambda kv: -kv[1])[:20]]
    return dict(versao=rede.get("versao"), eventos=rede.get("eventos", {}), formulas=sorted(formulas, key=lambda f: -f["n"])[:60],
                regras=regras[:max_regras], receitas=receitas, ligacoes_fortes=fortes, nos=len(nos), ligacoes=len(lg))


def _podar_registro():
    os.makedirs(REG, exist_ok=True)
    dias = sorted(f for f in os.listdir(REG) if f.endswith(".jsonl"))
    while len(dias) > DIAS:              # cada linha já foi digerida na rede na hora em que entrou
        os.remove(os.path.join(REG, dias.pop(0)))


def registrar(evento, dados):
    """Uma linha no registro de hoje + digere na rede. Nunca quebra quem chamou."""
    try:
        with _trava:
            os.makedirs(REG, exist_ok=True)
            lin = dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), evento=evento, **dados)
            with open(os.path.join(REG, time.strftime("%Y-%m-%d") + ".jsonl"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps(lin, ensure_ascii=False, default=str) + "\n")
            rede = _rede()
            _digerir(rede, evento, dados)
            rede["atualizada"] = time.strftime("%Y-%m-%d %H:%M")
            with open(REDE + ".tmp", "w", encoding="utf-8") as fh:
                json.dump(rede, fh, ensure_ascii=False)
            os.replace(REDE + ".tmp", REDE)
            _podar_registro()
    except Exception:
        import traceback; traceback.print_exc()


def enxuto(els):
    """Só o que interessa dos elementos (sem pontos/caminhos enormes)."""
    keep = ("tipo", "manual", "ignorar", "tempo_volta", "orbita", "luz", "linha_img", "vento", "comp", "paleta", "raio", "novo", "inteligente", "aparencia", "movimento")
    out = []
    for e in els or []:
        d = {k: e[k] for k in keep if k in e}
        if isinstance(d.get("vento"), dict):
            d["vento"] = {k: v for k, v in d["vento"].items() if isinstance(v, (int, float, str)) and k != "ref"}
        if isinstance(d.get("comp"), dict):
            d["comp"] = {k: d["comp"].get(k) for k in ("tipo", "entrada", "reacao")}
        out.append(d)
    return out


def registro_semana():
    os.makedirs(REG, exist_ok=True)
    out = []
    for f in sorted(os.listdir(REG)):
        if not f.endswith(".jsonl"):
            continue
        cont, n = {}, 0
        with open(os.path.join(REG, f), encoding="utf-8") as fh:
            for ln in fh:
                try:
                    ev = json.loads(ln).get("evento", "?")
                except Exception:
                    continue
                cont[ev] = cont.get(ev, 0) + 1
                n += 1
        out.append(dict(dia=f[:-6], linhas=n, eventos=cont))
    return out
