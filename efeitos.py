# -*- coding: utf-8 -*-
"""Direções marcadas pelo usuário com a ferramenta ✨ Efeitos (10/11, pedido do Douglas: "um pré-manual de instruções
para ele ler a imagem, transformar em site e já aplicar efeitos específicos"). Ideias juntadas de editores de imagem
(seleção por varinha/laço = forma exata), construtores de site por blocos (gatilhos, ação ao clicar) e animação
(ritmo, atraso, suavização). Lista completa: RELATORIOS…\\09NOV_imagem_para_site\\IDEIAS_FERRAMENTAS_DIRECAO.md

Cada direção é um elemento tipo "efeito" com caixa (fração da imagem), "forma" opcional (PNG da seleção da varinha
ou do laço, em data:) e o dicionário "efeito":
  alvo        auto | texto | objeto
  nome        texto : pulsar | piscar | onda | correr | digitar | falha | gradiente | aparecer | nenhum
              objeto: girar | parado | pulsar | flutuar | profundidade | brilho | aparecer
  modo        ciclo (pulsa `pulso` s, espera `espera` s) | aleatorio | continuo
  gatilho     sempre | mouse (ao passar o mouse) | clique | rolagem (ao aparecer na tela) | abrir (uma vez ao abrir)
  suave       suave | linear | elastico | quique        atraso (s antes de começar)
  intensidade 1..10   velocidade 1..10   sentido horario | anti   cor auto | #rrggbb
  acao        nenhuma | link | secao | janela | som     url, nova_aba, alvo_id, janela_texto
Devolve (nodos, css, js, remover). remover = lista de ("elipse", cx, cy, rx, ry) ou ("mascara", x0, y0, m) em px
da imagem cheia, para tirar do fundo o que o efeito precisa esconder (digitar/aparecer, objeto recortado)."""
import os, json, math, base64
import numpy as np, cv2

R_V4_PADRAO = 0.03
ESCONDE = ("digitar", "aparecer")          # efeitos que começam invisíveis: a letra/objeto sai do fundo


def _cruza(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _dentro(o, c):
    x, y, w, h = c
    ox, oy, ow, oh = o["caixa"]
    cx, cy = ox + ow / 2, oy + oh / 2
    return x <= cx <= x + w and y <= cy <= y + h


def _ehv4(o, modo, r_v4):
    return o["tipo"] == "esfera" and modo in ("misto", "recriado") and o.get("r", 0) >= r_v4 and not o.get("planeta") and not o.get("v3_estilo")


def forma_da_selecao(ef, w, h):
    """PNG (data:) da seleção da varinha/laço → máscara 0..1 do tamanho do recorte; None se não houver."""
    s = ef.get("forma") or ""
    if not s.startswith("data:image"):
        return None
    try:
        raw = base64.b64decode(s.split(",", 1)[1])
        m = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_UNCHANGED)
        if m is None:
            return None
        m = m[:, :, 3] if m.ndim == 3 and m.shape[2] == 4 else (m if m.ndim == 2 else m.max(axis=2))
        return cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    except Exception:
        return None


def mascara_letras(rec):
    """Traços de luz (letras) num recorte: brilho acima do fundo local. Devolve máscara 0/1."""
    V = rec.max(axis=2).astype(np.uint8)
    h, w = V.shape
    k = max(7, int(min(h, w) * 0.6)) | 1
    th = cv2.morphologyEx(V, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    if th.max() < 20:
        return np.zeros_like(V)
    lim, _ = cv2.threshold(th, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = ((th > max(22, lim * 0.8)) & (V > 90)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    minimo = max(6, int(0.0004 * h * w))
    keep = np.zeros(n, bool)
    keep[1:] = st[1:, cv2.CC_STAT_AREA] >= minimo
    return keep[lab].astype(np.uint8)


def separar_letras(m, max_letras=48, rec=None):
    """Letras = pedaços ligados da máscara (não colunas: num logo a aura e o traço decorativo ligam tudo e a divisão
    por coluna dava UMA letra só no NERAEL). Pedaços que se sobrepõem muito na horizontal (acento, pingo, contorno
    interno) viram uma letra. Um pedaço muito largo (traço que passa por baixo de várias letras) fica sozinho.
    Devolve lista de máscaras 0/1 do tamanho de m, da esquerda para a direita."""
    # separa pelo NÚCLEO claro das letras (a aura liga todas as letras de um neon); a aura volta depois pela folga
    if rec is not None and m.sum() > 50:
        V = rec.max(axis=2)
        vals = V[m > 0].astype(np.uint8).reshape(-1, 1)
        lim, _ = cv2.threshold(vals, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        for corte in (max(225.0, lim), max(150.0, lim)):        # núcleo quase branco primeiro; se sumir, o de Otsu
            nucleo = ((m > 0) & (V > corte)).astype(np.uint8)
            # pontes finas de aura entre letras vizinhas caem com uma erosão leve
            nucleo = cv2.erode(nucleo, np.ones((3, 3), np.uint8))
            if nucleo.sum() > 0.05 * m.sum():
                m = nucleo
                break
    # um "fechamento" de 1 px junta os pedaços de uma mesma letra quebrada pela leitura
    mm = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(mm, 8)
    pedacos = [dict(i=i, x0=st[i, 0], x1=st[i, 0] + st[i, 2], a=st[i, 4]) for i in range(1, n) if st[i, 4] >= 4]
    if not pedacos:
        return []
    larg = m.shape[1]
    pedacos.sort(key=lambda p: p["x0"])
    grupos = []
    for p in pedacos:
        w_ = p["x1"] - p["x0"]
        if w_ > 0.45 * larg:                       # traço decorativo comprido: sozinho
            grupos.append(dict(ids=[p["i"]], x0=p["x0"], x1=p["x1"], largo=True)); continue
        alvo = None
        for g in grupos:
            if g.get("largo"):
                continue
            sob = min(g["x1"], p["x1"]) - max(g["x0"], p["x0"])
            if sob > 0.5 * min(w_, g["x1"] - g["x0"]):
                alvo = g; break
        if alvo:
            alvo["ids"].append(p["i"]); alvo["x0"] = min(alvo["x0"], p["x0"]); alvo["x1"] = max(alvo["x1"], p["x1"])
        else:
            grupos.append(dict(ids=[p["i"]], x0=p["x0"], x1=p["x1"]))
    grupos.sort(key=lambda g: (g["x0"] + g["x1"]) / 2)
    while len(grupos) > max_letras:                # junta os vizinhos mais próximos
        j = min(range(len(grupos) - 1), key=lambda i: grupos[i + 1]["x0"] - grupos[i]["x1"])
        grupos[j]["ids"] += grupos[j + 1]["ids"]; grupos[j]["x1"] = max(grupos[j]["x1"], grupos[j + 1]["x1"]); del grupos[j + 1]
    saida = [(np.isin(lab, g["ids"]) & (m > 0)).astype(np.uint8) for g in grupos]
    # pedaço bem mais largo que os outros = duas letras encostadas: corta no vale da projeção por coluna
    if len(saida) >= 3:
        larguras = [g["x1"] - g["x0"] for g in grupos if not g.get("largo")]
        med = float(np.median(larguras)) if larguras else 0
        novo = []
        for g, s in zip(grupos, saida):
            w_ = g["x1"] - g["x0"]
            if not g.get("largo") and med > 0 and w_ > 1.6 * med:
                prj = s[:, g["x0"]:g["x1"]].sum(axis=0).astype(np.float32)
                a, b = int(0.3 * w_), int(0.7 * w_)
                corte = g["x0"] + a + int(np.argmin(prj[a:b]))
                e_, d_ = s.copy(), s.copy(); e_[:, corte:] = 0; d_[:, :corte] = 0
                novo += [q for q in (e_, d_) if q.sum() > 0]
            else:
                novo.append(s)
        saida = novo
    return saida


def cor_viva(px):
    """Cor viva (para a aura) dos pixels da letra: os mais saturados e claros, levados ao brilho máximo."""
    if len(px) == 0:
        return "#ffffff"
    hsv = cv2.cvtColor(px.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_BGR2HSV)[:, 0]
    sel = px[(hsv[:, 1] >= np.percentile(hsv[:, 1], 70)) & (hsv[:, 2] > 120)]
    if len(sel) < 5 or np.median(hsv[:, 1]) < 25:
        return "#ffffff"
    b, g, r = np.median(sel, axis=0)
    mx = max(1.0, b, g, r)
    b, g, r = [int(min(255, c * 255 / mx)) for c in (b, g, r)]
    return "#%02x%02x%02x" % (r, g, b)


def cfg_publica(f):
    """Só o que o site precisa saber em tempo de execução."""
    return dict(nome=f.get("nome") or "pulsar", modo=f.get("modo") or "ciclo", pulso=float(f.get("pulso") or 1.2),
                espera=float(f.get("espera") or 0), intensidade=float(f.get("intensidade") or 6), velocidade=float(f.get("velocidade") or 4),
                cor=f.get("cor") or "auto", gatilho=f.get("gatilho") or "sempre", suave=f.get("suave") or "suave",
                atraso=float(f.get("atraso") or 0), sentido=f.get("sentido") or "horario", acao=f.get("acao") or "nenhuma",
                url=f.get("url") or "", nova_aba=bool(f.get("nova_aba")), alvo_id=f.get("alvo_id") or "", janela_texto=f.get("janela_texto") or "",
                tecla=f.get("tecla") or "Enter")


def _lista(ef, f, img_full, nodos):
    """(10/11, Douglas: "ali é uma lista com barra de rolagem; tem que virar barra de rolagem com o mesmo design")
    A área marcada vira uma LISTA que rola: o fundo da área e todos os objetos com centro dentro dela vão para dentro
    de um contêiner com rolagem (o site move esses objetos para lá ao abrir). A imagem só mostra as linhas visíveis:
    `linhas_extra` repete a última linha no mesmo desenho, para a lista ter o que rolar até chegarem os itens de
    verdade. A barra de rolagem usa as cores da barra da imagem (faixa fina à direita da área)."""
    Hf, Wf = img_full.shape[:2]
    x, y, w, h = [float(v) for v in ef["caixa"]]
    x0, y0, x1, y1 = int(x * Wf), int(y * Hf), int((x + w) * Wf), int((y + h) * Hf)
    rec = img_full[y0:y1, x0:x1]
    if rec.size == 0:
        return
    faixa = rec[:, int(rec.shape[1] * 0.96):]
    V = faixa.max(axis=2)
    pol = faixa[V >= np.percentile(V, 85)]
    tri = faixa[V <= np.percentile(V, 40)]
    corp = np.median(pol, axis=0) if len(pol) else np.array([200, 200, 255])
    cort = np.median(tri, axis=0) if len(tri) else np.array([30, 20, 60])
    cfg = dict(nome="lista", linhas=int(f.get("linhas_extra") if f.get("linhas_extra") is not None else 1),
               polegar="rgb(%d %d %d)" % (corp[2], corp[1], corp[0]), trilho="rgb(%d %d %d / .55)" % (cort[2], cort[1], cort[0]))
    # a barra fica DEPOIS da área (largura + a barra): o conteúdo tem exatamente a largura da área da imagem
    nodos.append((3, '<div class="fx-lista" id="%s" data-fx=\'%s\' data-caixa=\'%s\' style="left:%.4f%%;top:%.4f%%;width:calc(%.4f%% + .55cqw);height:%.4f%%"></div>' % (
        ef["id"], json.dumps(cfg), json.dumps([x, y, w, h]), x * 100, y * 100, w * 100, h * 100)))


def _orbitar(ef, f, els, Wf, Hf, remover, esc):
    """Direção "orbitar": contas da área → órbitas da esfera grande mais perto (no formato do motor V4).
    esc = resolução de trabalho / imagem cheia (as contas e a esfera estão em px de trabalho)."""
    import vetorizador as VZ
    x, y, w, h = [float(v) for v in ef["caixa"]]
    Wt, Ht = Wf * esc, Hf * esc
    grandes = [e for e in els if e["tipo"] == "esfera" and e.get("r", 0) >= 0.05 and not e.get("planeta")]
    if not grandes:
        ef["_aviso"] = "nenhuma esfera grande para orbitar"; return
    acx, acy = (x + w / 2) * Wt, (y + h / 2) * Ht
    alvo = min(grandes, key=lambda g: math.hypot(acx - g["cx"] * Wt, acy - g["cy"] * Ht) / (g["r"] * Wt))
    cx, cy, r = alvo["cx"] * Wt, alvo["cy"] * Ht, alvo["r"] * Wt
    contas = [q for q in (alvo.get("_contas") or []) if x * Wt <= q["cx"] <= (x + w) * Wt and y * Ht <= q["cy"] <= (y + h) * Ht]
    if not contas:
        ef["_aviso"] = "nenhuma bolinha achada dentro da área"; return
    vel = float(f.get("velocidade") or 4)
    sentido = -1 if (f.get("sentido") or "horario") == "anti" else 1
    caminho = [[px_ * Wt, py_ * Ht] for pp in (ef.get("percursos") or []) for px_, py_ in pp]
    orbs = []
    if len(caminho) >= 2:
        # elipse centrada na esfera ajustada ao caminho desenhado + às próprias contas (A x² + B xy + C y² = 1)
        Pt = np.array([[px_ - cx, py_ - cy] for px_, py_ in caminho] + [[q["cx"] - cx, q["cy"] - cy] for q in contas], np.float64)
        Xm = np.stack([Pt[:, 0] ** 2, Pt[:, 0] * Pt[:, 1], Pt[:, 1] ** 2], axis=1)
        A_, B_, C_ = np.linalg.lstsq(Xm, np.ones(len(Pt)), rcond=None)[0]
        M = np.array([[A_, B_ / 2], [B_ / 2, C_]])
        ev, evec = np.linalg.eigh(M)
        if ev.min() > 0:
            a0, b0 = 1 / math.sqrt(ev[0]), 1 / math.sqrt(ev[1])
            ang = math.degrees(math.atan2(evec[1, 0], evec[0, 0]))
            if ang > 90: ang -= 180
            if ang < -90: ang += 180
            g = dict(a=a0, b=b0, ang=ang)
            orbs = VZ.contas_nos_aneis(cx, cy, r, contas, [g], volta_s=120.0 / vel, sentido=sentido)
            if not orbs:   # conta um pouco fora do traço desenhado: anel parecido passando por ela
                orbs = [dict(o, dur=120.0 / vel, sentido=sentido) for o in VZ.aneis_das_contas(cx, cy, r, contas)]
    if not orbs:
        orbs = [dict(o, dur=120.0 / vel, sentido=sentido) for o in VZ.aneis_das_contas(cx, cy, r, contas)]
    alvo.setdefault("_orbitas", [])
    for o in orbs:
        q = o["sat"]
        o["mini"] = True                 # desenho de miniatura da esfera (corpo, aro neon, malha), não bola lisa
        alvo["_orbitas"].append(o)
        remover.append(("circulo", q["cx"] / esc, q["cy"] / esc, q["r"] * 1.9 / esc))
        alvo.setdefault("_reparos", []).append(dict(cx=cx, cy=cy, a=o["a"] * r, b=o["b"] * r, ang=o["ang"], qx=q["cx"], qy=q["cy"], qr=q["r"] * 1.9))
    ef["_orbitando"] = len(orbs)


def aplicar(els, img_full, pasta, modo, r_v4=R_V4_PADRAO, escala_trab=1.0):
    Hf, Wf = img_full.shape[:2]
    nodos, remover = [], []
    for ef in [e for e in els if e["tipo"] == "efeito"]:
        ef["_decoracao"] = True                     # a área em si não é desenhada; quem desenha são as camadas abaixo
        f = dict(ef.get("efeito") or {})
        x, y, w, h = [float(v) for v in ef["caixa"]]
        if w <= 0 or h <= 0:
            continue
        # só o que o site desenha de verdade (decoração e satélite absorvido ficam no fundo: aí a área vira objeto)
        dentro = [o for o in els if o is not ef and o["tipo"] not in ("efeito", "texto", "nuvem") and not o.get("ignorar")
                  and not o.get("_decoracao") and not o.get("absorvida") and _dentro(o, ef["caixa"])]
        nome = f.get("nome") or "pulsar"
        alvo = f.get("alvo") or "auto"
        if alvo == "auto":
            alvo = "objeto" if (nome in ("girar", "parado", "flutuar", "profundidade", "brilho", "teclado") or (dentro and f.get("tem_texto") is False) or ef.get("forma")) else "texto"
        # (10/11 20:15, Douglas) "pulsar" numa área SEM texto (galáxia, nebulosa, o canto roxo): é PULSO DE LUZ com a
        # própria cor da área — pega as cores que já estão lá e aumenta o brilho delas (antes procurava "letras" e
        # deixava esbranquiçado)
        if alvo == "texto" and (f.get("alvo") or "auto") == "auto" and nome in ("pulsar", "piscar", "brilho") and not any(
                o["tipo"] == "texto" and not o.get("ignorar") and _cruza(o["caixa"], ef["caixa"]) for o in els):
            alvo = "luz"
        ef["_alvo"] = alvo
        pub = cfg_publica(f)
        x0, y0, x1, y1 = max(0, int(x * Wf)), max(0, int(y * Hf)), min(Wf, int((x + w) * Wf)), min(Hf, int((y + h) * Hf))
        rec = img_full[y0:y1, x0:x1]
        if rec.size == 0:
            continue
        if nome == "lista":
            _lista(ef, f, img_full, nodos)
            continue
        if alvo == "luz":
            hh, ww = rec.shape[:2]
            a = forma_da_selecao(ef, ww, hh)
            if a is None:
                a = np.zeros((hh, ww), np.float32)
                cv2.ellipse(a, (ww // 2, hh // 2), (max(1, ww // 2 - 1), max(1, hh // 2 - 1)), 0, 0, 360, 1.0, -1)
                a = cv2.GaussianBlur(a, (0, 0), max(2.0, min(ww, hh) * 0.12))
            else:
                a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), max(1.5, min(ww, hh) * 0.04))
            k = float(f.get("intensidade") or 6) / 10.0
            hsv = cv2.cvtColor(rec, cv2.COLOR_BGR2HSV).astype(np.float32)
            hsv[..., 2] = np.clip(hsv[..., 2] * (1 + 0.55 * k) + 6 * k, 0, 255)
            hsv[..., 1] = np.clip(hsv[..., 1] * (1 + 0.3 * k), 0, 255)
            viva = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
            # onde já tem luz (nuvem, braços, estrelas) pulsa mais; o céu escuro quase não muda
            v = cv2.cvtColor(rec, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
            peso = np.clip(0.35 + v * 1.4, 0, 1)
            alfa = np.clip(a * peso, 0, 1)
            arq = "assets/luz_%s.png" % ef["id"]
            cv2.imwrite(os.path.join(pasta, arq), np.dstack([viva, (alfa * 255).astype(np.uint8)]))
            per = max(1.2, float(f.get("pulso") or 1.2) * 2 + float(f.get("espera") or 0.6))
            nodos.append((1.5, '<div class="fx-luz" aria-hidden="true" data-de="%s" style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;--per:%.2fs;--atr:%.2fs">'
                               '<img src="%s" alt="" draggable="false"></div>' % (ef["id"], x0 / Wf * 100, y0 / Hf * 100, (x1 - x0) / Wf * 100, (y1 - y0) / Hf * 100,
                                                                                 per, float(f.get("atraso") or 0), arq)))
            continue
        if nome == "orbitar":
            # (10/11, Douglas) as bolinhas DENTRO da área andam em volta da esfera grande mais perto, pelo caminho que
            # ele desenhou em cima da linha (Percurso na área ✨). Sem caminho: anel deitado que passa por cada uma.
            _orbitar(ef, f, els, Wf, Hf, remover, escala_trab)
            continue
        if alvo == "objeto":
            if dentro and not ef.get("forma"):
                for o in dentro:
                    o["_direcao"] = f
                    o["_fx"] = pub
                    if nome == "parado":
                        o["_mov_fx"] = "nenhum"
                    elif nome == "girar" and not _ehv4(o, modo, r_v4):
                        o["_mov_fx"] = "girar"
                    elif nome in ("pulsar", "flutuar"):
                        o["_mov_fx"] = nome
                ef["_objetos"] = [o["id"] for o in dentro]
                continue
            # sem elemento dentro (ou com forma da varinha/laço): a área vira objeto recortado e sai do fundo
            hh, ww = rec.shape[:2]
            a = forma_da_selecao(ef, ww, hh)
            if a is None:
                a = np.zeros((hh, ww), np.float32)
                cv2.ellipse(a, (ww // 2, hh // 2), (max(1, ww // 2 - 1), max(1, hh // 2 - 1)), 0, 0, 360, 1.0, -1)
                remover.append(("elipse", (x0 + x1) / 2, (y0 + y1) / 2, ww / 2, hh / 2))
            else:
                remover.append(("mascara", x0, y0, (a > 0.4).astype(np.uint8)))
            a = cv2.GaussianBlur(a, (0, 0), max(0.8, min(ww, hh) * 0.012))
            arq = "assets/fx_%s.png" % ef["id"]
            cv2.imwrite(os.path.join(pasta, arq), np.dstack([rec, (np.clip(a, 0, 1) * 255).astype(np.uint8)]))
            mov = {"parado": "nenhum", "girar": "girar", "pulsar": "pulsar", "flutuar": "flutuar"}.get(nome, "nenhum")
            nodos.append((6, '<div class="el fx-obj" id="%s" data-tipo="efeito" data-mov="%s" data-dir-vel="%.2f" data-dir-sentido="%s" data-fx=\'%s\' '
                             'style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%"><div class="mov"><img src="%s" alt="" draggable="false" '
                             'style="width:100%%;height:100%%;display:block"></div></div>' % (
                                 ef["id"], mov, pub["velocidade"], pub["sentido"], json.dumps(pub).replace("'", "&#39;"),
                                 x * 100, y * 100, w * 100, h * 100, arq)))
            continue
        # ---------------- TEXTO: achar as letras e copiar cada uma numa camada própria
        if nome == "nenhum" and pub["acao"] == "nenhuma":
            continue
        m = mascara_letras(rec)
        sel = forma_da_selecao(ef, rec.shape[1], rec.shape[0])
        if sel is not None:
            m = (m.astype(bool) & (sel > 0.4)).astype(np.uint8)
        if m.sum() == 0:
            ef["_letras"] = 0
            continue
        seg = separar_letras(m, rec=rec)
        pad = max(2, int(0.08 * (y1 - y0)))
        letras_html = []
        for k, ml in enumerate(seg):
            ys, xs = np.nonzero(ml)
            if len(ys) == 0:
                continue
            lx0, lx1 = max(0, int(xs.min()) - pad), min(m.shape[1], int(xs.max()) + 1 + pad)
            ly0, ly1 = max(0, int(ys.min()) - pad), min(m.shape[0], int(ys.max()) + 1 + pad)
            mm = ml[ly0:ly1, lx0:lx1].astype(np.float32)
            alfa = cv2.GaussianBlur(cv2.dilate(mm, np.ones((3, 3), np.uint8), iterations=max(1, pad // 2)), (0, 0), max(0.8, pad * 0.4))
            alfa = np.clip(alfa * 1.4, 0, 1)
            pedaco = rec[ly0:ly1, lx0:lx1]
            cor = cor_viva(pedaco[mm > 0])
            arq = "assets/fx_%s_%02d.png" % (ef["id"], k)
            cv2.imwrite(os.path.join(pasta, arq), np.dstack([pedaco, (alfa * 255).astype(np.uint8)]))
            if nome in ESCONDE:      # começa invisível: a letra (com a aura) sai do fundo
                remover.append(("mascara", x0 + lx0, y0 + ly0, (alfa > 0.05).astype(np.uint8)))
            gx, gy = (x0 + lx0) / Wf, (y0 + ly0) / Hf
            gw, gh = (lx1 - lx0) / Wf, (ly1 - ly0) / Hf
            letras_html.append('<img class="fx-letra" src="%s" alt="" draggable="false" data-cor="%s" style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%">' % (
                arq, cor, (gx - x) / w * 100, (gy - y) / h * 100, gw / w * 100, gh / h * 100))
        ef["_letras"] = len(letras_html)
        if not letras_html:
            continue
        clic = pub["gatilho"] in ("mouse", "clique") or pub["acao"] != "nenhuma"
        nodos.append((11, '<div class="el fx-grupo%s" id="%s" data-fx=\'%s\' style="left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%"%s>%s</div>' % (
            " fx-clicavel" if clic else "", ef["id"], json.dumps(pub).replace("'", "&#39;"), x * 100, y * 100, w * 100, h * 100,
            ' role="button" tabindex="0"' if pub["acao"] != "nenhuma" else "", "".join(letras_html))))
    tem_obj = any(e.get("_fx") or e.get("z") for e in els)
    if not nodos and not tem_obj:
        return [], "", "", remover
    return nodos, CSS, JS, remover


CSS = """
.fx-luz{position:absolute;pointer-events:none;z-index:1}.fx-luz img{width:100%;height:100%;display:block;opacity:0;animation:fx-luz var(--per) ease-in-out var(--atr) infinite}
@keyframes fx-luz{0%,100%{opacity:0}50%{opacity:1}}
@media (prefers-reduced-motion:reduce){.fx-luz img{animation:none}}
.fx-grupo{position:absolute;pointer-events:none;z-index:11}
/* camada de cópia das letras: sem a entrada 3D dos objetos (as letras do fundo ficam paradas: entrar voando mostrava duas) */
.palco .el.fx-grupo,.entrada3d.anim-css .el.fx-grupo{animation:none!important;transform-style:flat;opacity:1}
.fx-grupo.fx-clicavel{pointer-events:auto;cursor:pointer}
.fx-grupo .fx-letra{position:absolute;display:block;pointer-events:none;will-change:filter,transform,opacity}
.fx-grupo[data-esconde] .fx-letra{opacity:0}
.fx-obj .mov{width:100%;height:100%}
.fx-lista{position:absolute;z-index:3;overflow-y:auto;overflow-x:hidden;scrollbar-width:thin;scrollbar-color:var(--polegar) var(--trilho);border-radius:.6cqw}
.fx-lista::-webkit-scrollbar{width:.55cqw}.fx-lista::-webkit-scrollbar-track{background:var(--trilho);border-radius:1cqw}
.fx-lista::-webkit-scrollbar-thumb{background:var(--polegar);border-radius:1cqw;box-shadow:0 0 .6cqw var(--polegar)}
.fx-lista-conteudo{position:relative;width:100%}
.fx-lista-conteudo>.el{position:absolute}
[data-fxg]:not(.fx-ativo) .mov{animation-play-state:paused!important}
.fx-janela{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;background:rgba(5,5,20,.55);backdrop-filter:blur(3px)}
.fx-janela>div{max-width:min(560px,86vw);padding:22px 26px;border-radius:16px;background:rgba(18,16,48,.92);color:#fff;font:16px/1.5 system-ui;
  border:1px solid rgba(255,255,255,.25);box-shadow:0 0 30px rgba(140,110,255,.45)}
.fx-janela button{margin-top:14px;padding:6px 16px;border-radius:999px;border:1px solid #fff6;background:#ffffff18;color:#fff;cursor:pointer}
"""

JS = r"""
(function(){
  const PARADO = /[?&]parado=1/.test(location.search) || document.body.classList.contains('anim-nenhuma');
  const esperar = s => new Promise(r => setTimeout(r, s * 1000));
  const EASE = {suave:'ease-in-out', linear:'linear', elastico:'cubic-bezier(.34,1.56,.64,1)', quique:'cubic-bezier(.68,-.6,.32,1.6)'};
  const ler = e => { try { return JSON.parse(e.dataset.fx || '{}'); } catch (x) { return {}; } };
  // ---- ação ao clicar (o site funcionando): link, parte da página, janela, som
  function som(){ try { const A = new (window.AudioContext || window.webkitAudioContext)(), t = A.currentTime;
    [660, 990].forEach((fq, i) => { const o = A.createOscillator(), g = A.createGain(); o.type = 'sine'; o.frequency.value = fq;
      g.gain.setValueAtTime(0, t + i * .09); g.gain.linearRampToValueAtTime(.18, t + i * .09 + .02); g.gain.exponentialRampToValueAtTime(.001, t + i * .09 + .35);
      o.connect(g); g.connect(A.destination); o.start(t + i * .09); o.stop(t + i * .09 + .4); }); } catch (x) {} }
  function janela(txt){ const d = document.createElement('div'); d.className = 'fx-janela';
    d.innerHTML = '<div></div>'; d.firstChild.textContent = txt || ''; const b = document.createElement('button'); b.textContent = 'Fechar'; d.firstChild.appendChild(b);
    d.onclick = ev => { if (ev.target === d || ev.target === b) d.remove(); }; document.body.appendChild(d); }
  function agir(f){ if (f.acao === 'link' && f.url) { if (f.nova_aba) open(f.url, '_blank', 'noopener'); else location.href = f.url; }
    else if (f.acao === 'secao' && f.alvo_id) { const a = document.getElementById(f.alvo_id); if (a) a.scrollIntoView({behavior:'smooth', block:'center'}); }
    else if (f.acao === 'janela') janela(f.janela_texto); else if (f.acao === 'som') som(); }
  // ---- quando: sempre / ao passar o mouse / ao clicar / ao aparecer na rolagem / uma vez ao abrir
  function gatilho(alvo, f, rodar, parar){
    if (f.acao && f.acao !== 'nenhuma') { alvo.style.cursor = 'pointer'; alvo.addEventListener('click', () => agir(f)); }
    const g = f.gatilho || 'sempre';
    if (g === 'mouse') { alvo.addEventListener('pointerenter', () => rodar(true)); alvo.addEventListener('pointerleave', () => parar && parar()); }
    else if (g === 'clique') alvo.addEventListener('click', () => rodar(false));
    else if (g === 'duplo') alvo.addEventListener('dblclick', () => rodar(false));
    else if (g === 'tecla') addEventListener('keydown', ev => { const t = (f.tecla || 'Enter');
      if (ev.key === t || ev.key.toLowerCase() === t.toLowerCase() || (t.toLowerCase() === 'espaço' && ev.key === ' ')) rodar(false); });
    else if (g === 'rolagem') { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.disconnect(); setTimeout(() => rodar(false), (f.atraso || 0) * 1000); } }), {threshold:.4}); io.observe(alvo); }
    else if (g === 'abrir') setTimeout(() => rodar(false), (f.atraso || 0) * 1000);
    else setTimeout(() => rodar(true), (f.atraso || 0) * 1000); }
  // objeto girando no plano: velocidade e sentido marcados (inline !important vence a regra geral)
  document.querySelectorAll('[data-dir-vel]').forEach(e => { const m = e.querySelector('.mov'); if (!m) return;
    const v = parseFloat(e.dataset.dirVel) || 4; m.style.setProperty('animation-duration', (80 / v).toFixed(2) + 's', 'important');
    m.style.setProperty('animation-direction', e.dataset.dirSentido === 'anti' ? 'reverse' : 'normal', 'important'); });
  // ---------------- TEXTO (letras copiadas da imagem)
  document.querySelectorAll('.fx-grupo').forEach(g => {
    const f = ler(g), L = [...g.querySelectorAll('.fx-letra')], I = Math.max(.1, (f.intensidade || 6) / 10), k = 5 / Math.max(1, f.velocidade || 4);
    const ease = EASE[f.suave] || 'ease-in-out';
    const cor = el => f.cor && f.cor !== 'auto' ? f.cor : (el.dataset.cor || '#ffffff');
    const R0 = 'brightness(1) drop-shadow(0 0 0px rgba(0,0,0,0)) hue-rotate(0deg)';
    const aceso = (c, x) => `brightness(${(1 + .75 * I * x).toFixed(2)}) drop-shadow(0 0 ${(3 + 9 * I * x).toFixed(1)}px ${c}) hue-rotate(0deg)`;
    if (f.nome === 'digitar' || f.nome === 'aparecer') g.setAttribute('data-esconde', '');
    function quadros(el, i){ const c = cor(el);
      switch (f.nome) {
        case 'piscar': return [{filter:R0}, {filter:aceso(c, 1), offset:.08}, {filter:'brightness(.5) drop-shadow(0 0 0px rgba(0,0,0,0)) hue-rotate(0deg)', offset:.16},
          {filter:aceso(c, .9), offset:.3}, {filter:'brightness(.7) drop-shadow(0 0 0px rgba(0,0,0,0)) hue-rotate(0deg)', offset:.38}, {filter:aceso(c, 1), offset:.5}, {filter:R0}];
        case 'correr': return [{filter:R0}, {filter:aceso('#ffffff', 1.2), offset:.35}, {filter:R0}];
        case 'gradiente': return [{filter:'brightness(1.05) drop-shadow(0 0 0px rgba(0,0,0,0)) hue-rotate(0deg)'}, {filter:`brightness(${1 + .3 * I}) drop-shadow(0 0 ${4 * I}px ${c}) hue-rotate(${Math.round(180 * I)}deg)`}, {filter:'brightness(1.05) drop-shadow(0 0 0px rgba(0,0,0,0)) hue-rotate(360deg)'}];
        case 'falha': { const d = () => ((Math.random() - .5) * 10 * I).toFixed(1) + 'px';
          return [{transform:'translate(0,0)', filter:R0}, {transform:`translate(${d()},0)`, filter:`brightness(1.6) hue-rotate(${Math.round(90 * I)}deg) drop-shadow(0 0 0px rgba(0,0,0,0))`, offset:.2},
            {transform:`translate(${d()},${d()})`, filter:R0, offset:.4}, {transform:`translate(${d()},0)`, filter:`brightness(.6) hue-rotate(-60deg) drop-shadow(0 0 0px rgba(0,0,0,0))`, offset:.6}, {transform:'translate(0,0)', filter:R0}]; }
        case 'digitar': return [{opacity:0, filter:aceso(c, 1.3)}, {opacity:1, filter:aceso(c, 1.3), offset:.2}, {opacity:1, filter:R0}];
        case 'aparecer': return [{opacity:0, transform:'translateY(35%) scale(.92)', filter:R0}, {opacity:1, transform:'translateY(0) scale(1)', filter:R0}];
        default: return [{filter:R0}, {filter:aceso(c, 1)}, {filter:R0}]; } }
    const fica = f.nome === 'digitar' || f.nome === 'aparecer';
    const pulsa = (el, i, dur, atraso) => el.animate(quadros(el, i), {duration: dur * 1000, delay: (atraso || 0) * 1000, easing: ease, fill: fica ? 'forwards' : 'none'}).finished.catch(() => {});
    let ligado = false, rodando = false;
    async function uma(){
      const dur = f.modo === 'ciclo' ? Math.max(.1, f.pulso || 1.2) : 1.6 * k;
      if (['onda', 'correr', 'digitar', 'aparecer', 'gradiente'].includes(f.nome)) {
        const passo = (f.nome === 'digitar' ? dur : dur * .6) / Math.max(1, L.length), cada = Math.max(.15, dur * (f.nome === 'correr' ? .25 : f.nome === 'digitar' ? .3 : .45));
        await Promise.all(L.map((el, i) => pulsa(el, i, cada, i * passo)));
      } else await Promise.all(L.map((el, i) => pulsa(el, i, dur))); }
    async function rodar(repetir){
      if (PARADO) { if (fica) L.forEach(el => el.style.opacity = 1); return; }
      ligado = true; if (rodando) return; rodando = true;
      if (f.modo === 'aleatorio' && !fica && repetir) {
        await Promise.all(L.map(async (el, i) => { await esperar(Math.random() * 2.5 * k);
          while (ligado) { await pulsa(el, i, (.6 + Math.random() * 1.1) * (f.nome === 'piscar' ? 1.4 : 1) * k); await esperar((.4 + Math.random() * 3) * k); } }));
      } else {
        do { await uma(); if (fica) break; if (f.modo === 'ciclo' && f.espera) await esperar(f.espera); } while (repetir && ligado);
      }
      rodando = false; }
    gatilho(g, f, rodar, () => { ligado = false; });
  });
  // ---------------- OBJETOS (elementos com direção ✨ e áreas recortadas)
  document.querySelectorAll('.el[data-fx]').forEach(e => {
    const f = ler(e), m = e.querySelector('.mov') || e, I = Math.max(.1, (f.intensidade || 6) / 10);
    if (f.gatilho && f.gatilho !== 'sempre' && ['girar', 'pulsar', 'flutuar'].includes(f.nome)) e.setAttribute('data-fxg', f.gatilho);
    const parar = () => e.classList.remove('fx-ativo');
    const rodar = () => {
      if (PARADO) return; e.classList.add('fx-ativo');
      if (f.nome === 'aparecer') m.animate([{opacity:0, transform:'translateY(12%) scale(.9)'}, {opacity:1, transform:'none'}], {duration:900 * 5 / Math.max(1, f.velocidade || 4), easing:EASE[f.suave] || 'ease-out', fill:'forwards'});
      if (f.nome === 'brilho') m.animate([{filter:'brightness(1)'}, {filter:`brightness(${1 + .6 * I}) drop-shadow(0 0 ${8 * I}px #fff)`}, {filter:'brightness(1)'}], {duration:900, easing:'ease-in-out'});
      if (['girar', 'pulsar', 'flutuar'].includes(f.nome) && (f.gatilho === 'clique' || f.gatilho === 'rolagem' || f.gatilho === 'abrir')) setTimeout(parar, 2500);
    };
    if (f.nome === 'aparecer' && !PARADO) m.style.opacity = 0;
    if (f.nome === 'brilho' && (!f.gatilho || f.gatilho === 'sempre')) f.gatilho = 'mouse';
    if (f.nome === 'profundidade' && !PARADO) {
      // profundidade com o mouse (paralaxe): perto se move mais
      const palco = e.closest('.palco') || document.body, prof = 0.4 + I * 2.2;
      palco.addEventListener('pointermove', ev => { const b = palco.getBoundingClientRect(); const mx = (ev.clientX - b.left) / b.width - .5, my = (ev.clientY - b.top) / b.height - .5;
        m.style.translate = `${(-mx * prof).toFixed(2)}% ${(-my * prof).toFixed(2)}%`; });
    }
    gatilho(e, f, rodar, parar);
  });
  // ---------------- MOVER COM AS SETAS (objetos marcados "teclado"): cada seta empurra; fica dentro da tela
  const doTeclado = [...document.querySelectorAll('.el[data-fx]')].filter(e => ler(e).nome === 'teclado');
  if (doTeclado.length) {
    const pos = new Map(doTeclado.map(e => [e, [0, 0]]));
    addEventListener('keydown', ev => {
      const d = {ArrowLeft:[-1, 0], ArrowRight:[1, 0], ArrowUp:[0, -1], ArrowDown:[0, 1]}[ev.key]; if (!d) return;
      ev.preventDefault();
      doTeclado.forEach(e => { const f = ler(e), passo = 0.6 + 0.25 * (f.velocidade || 4), p = pos.get(e);
        const palco = e.closest('.palco') || document.body, bp = palco.getBoundingClientRect(), be = e.getBoundingClientRect();
        const L = (be.left - bp.left) / bp.width * 100 - p[0], T = (be.top - bp.top) / bp.height * 100 - p[1];
        const lw = be.width / bp.width * 100, lh = be.height / bp.height * 100;
        p[0] = Math.max(-L, Math.min(100 - L - lw, p[0] + d[0] * passo)); p[1] = Math.max(-T, Math.min(100 - T - lh, p[1] + d[1] * passo));
        e.style.transition = 'translate .12s ease-out';
        e.style.translate = `${(p[0] * bp.width / 100).toFixed(1)}px ${(p[1] * bp.height / 100).toFixed(1)}px`; });
    });
  }
  // ---------------- LISTA COM BARRA DE ROLAGEM: o fundo da área e os objetos de dentro passam para um contêiner que rola
  function montarListas(){
    document.querySelectorAll('.fx-lista').forEach(ls => {
      const f = ler(ls), cx = JSON.parse(ls.dataset.caixa), palco = ls.closest('.palco') || document.body;
      const bp = palco.getBoundingClientRect(), bl = ls.getBoundingClientRect(); if (!bl.height) return;
      let inner = ls.querySelector('.fx-lista-conteudo');
      if (!inner) { inner = document.createElement('div'); inner.className = 'fx-lista-conteudo'; ls.appendChild(inner);
        // objetos de dentro (centro dentro da área) vão para o contêiner, guardando a posição em fração da área
        // posição pela caixa escrita no elemento (% do palco), não pelo retângulo na tela (a entrada 3D ainda
        // está escalando os objetos quando a lista monta e o retângulo sai errado)
        [...palco.querySelectorAll(':scope > .el')].forEach(e => {
          const L = parseFloat(e.style.left) / 100, T = parseFloat(e.style.top) / 100, Wd = parseFloat(e.style.width) / 100, Hd = parseFloat(e.style.height) / 100;
          if (!isFinite(L) || !isFinite(T) || !isFinite(Wd) || !isFinite(Hd)) return;
          const ecx = L + Wd / 2, ecy = T + Hd / 2;
          if (ecx < cx[0] || ecx > cx[0] + cx[2] || ecy < cx[1] || ecy > cx[1] + cx[3]) return;
          e.dataset.lx = (L - cx[0]) / cx[2]; e.dataset.ly = (T - cx[1]) / cx[3];
          e.dataset.lw = Wd / cx[2]; e.dataset.lh = Hd / cx[3]; inner.appendChild(e); }); }
      [...inner.querySelectorAll('.fx-lista-fundo')].forEach(b => b.remove());
      // tudo em % (não depende do tamanho medido na hora): k = altura do conteúdo em "áreas"
      const linhas = Math.max(0, f.linhas || 0), k = 1 + 0.5 * linhas;
      inner.style.height = (100 * k) + '%';
      // largura exata da área (a barra do navegador tem largura variável; com 100% o conteúdo encolhia)
      inner.style.width = (cx[2] * 100) + 'cqw';        // cqw = % da largura do palco (vale em qualquer tamanho de tela)
      const fundo = getComputedStyle(palco).backgroundImage;
      // faixa do conteúdo (topo e altura em fração da ÁREA) mostrando a área da imagem a partir de "desde" (fração da área)
      const faixa = (topo, alto, desde, img) => { const w = document.createElement('div'); w.className = 'fx-lista-fundo';
        w.style.cssText = `position:absolute;left:0;top:${100 * topo / k}%;width:100%;height:${100 * alto / k}%;overflow:hidden;z-index:0`;
        const b = document.createElement('div');
        b.style.cssText = `position:absolute;left:${-100 * cx[0] / cx[2]}%;top:${-100 * (cx[1] / cx[3] + desde) / alto}%;width:${100 / cx[2]}%;height:${100 / (cx[3] * alto)}%;` +
          `background-image:${img || fundo};background-size:100% 100%;background-repeat:no-repeat`;
        w.appendChild(b); inner.insertBefore(w, inner.firstChild); };
      faixa(0, 1, 0);
      // linhas a mais: a metade de baixo da área, da imagem ORIGINAL (com os desenhos, parados), no mesmo design
      for (let j = 0; j < linhas; j++) faixa(1 + 0.5 * j, 0.5, 0.5, 'url(assets/original.jpg)');
      [...inner.querySelectorAll(':scope > .el')].forEach(e => { e.style.left = (e.dataset.lx * 100) + '%'; e.style.top = (e.dataset.ly * 100 / k) + '%';
        e.style.width = (e.dataset.lw * 100) + '%'; e.style.height = (e.dataset.lh * 100 / k) + '%'; });
      ls.style.setProperty('--polegar', f.polegar || '#c9b8ff'); ls.style.setProperty('--trilho', f.trilho || 'rgb(20 16 50 / .5)');
    });
  }
  if (document.querySelector('.fx-lista')) { setTimeout(montarListas, 50); addEventListener('resize', () => setTimeout(montarListas, 50)); }
  // ordem de camadas escolhida (trazer à frente / mandar para trás)
  document.querySelectorAll('[data-zmais]').forEach(e => { e.style.zIndex = (parseInt(getComputedStyle(e).zIndex) || 5) + parseInt(e.dataset.zmais || 0); });
})();
"""
