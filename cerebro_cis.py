# -*- coding: utf-8 -*-
"""Cérebro do CIS (12/11, Douglas): o aprendizado do programa num GRAFO, no espírito do cérebro do Nerael.

Não é uma tabela de registros soltos: é uma rede de nós (conceitos) ligados por pesos que crescem com o uso.
  nós    "tipo:esfera", "tam:grande", "luz:clara", "lugar:topo", "acao:apagou", "acao:manteve", "motor:consenso",
         "sit:forte · textura · fino" ... (um nó novo nasce na primeira vez que o conceito aparece)
  arestas peso semântico entre dois nós (positivo = andam juntos, negativo = um exclui o outro) + quantas vezes
         a ligação foi vista. Usar reforça (regra de Hebb: "dispararam juntos, ligam juntos"); apagar enfraquece.
  regras nascem sozinhas quando uma ligação fica forte e bem vista (peso alto com muitas confirmações).
As ferramentas consultam o grafo por ATIVAÇÃO: acendem os nós da situação atual e a energia se espalha pelas
arestas (2 passos, com perda). O nó de ação mais aceso é a sugestão; a força e o número de vezes dão a confiança.

Tudo fica num arquivo só: aprendizado/cerebro_cis.json (nunca apagado; cresce com o uso).
"""
import json
import math
import os
import threading
import time

RAIZ = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(RAIZ, "aprendizado", "cerebro_cis.json")
_TRAVA = threading.Lock()
_G = None

TAXA = 0.25          # quanto uma experiência mexe no peso (o peso tende ao valor visto: média móvel)
PERDA = 0.5          # energia que passa de um nó para o vizinho em cada passo da ativação


class Grafo:
    def __init__(self, d=None):
        d = d or {}
        self.nos = d.get("nos", {})                  # nome -> {n: vezes visto, desde: data}
        self.arestas = d.get("arestas", {})          # "a|b" (a < b) -> [peso, vezes]
        self.historico = d.get("historico", [])      # resumo por dia: experiências, nós, arestas
        self.adj = {}                                # índice: nó -> chaves das arestas dele (para andar rápido)
        for k in self.arestas:
            a, b = k.split("|", 1)
            self.adj.setdefault(a, []).append(k); self.adj.setdefault(b, []).append(k)

    # ---------------- crescer
    def no(self, nome):
        q = self.nos.get(nome)
        if q is None:
            q = self.nos[nome] = dict(n=0, desde=time.strftime("%Y-%m-%d"))
        q["n"] += 1
        return nome

    @staticmethod
    def _k(a, b):
        return a + "|" + b if a < b else b + "|" + a

    def reforcar(self, a, b, valor=1.0):
        """Liga a e b com o valor visto (+1 juntos, -1 um exclui o outro). Média móvel: peso → valor."""
        if a == b:
            return
        k = self._k(a, b)
        if k not in self.arestas:
            self.adj.setdefault(a, []).append(k); self.adj.setdefault(b, []).append(k)
        p, n = self.arestas.get(k, [0.0, 0])
        taxa = max(TAXA, 1.0 / (n + 1))              # as primeiras vezes contam mais (aprende rápido no começo)
        self.arestas[k] = [round(p + taxa * (valor - p), 4), n + 1]

    def experiencia(self, situacao, acao, valor=1.0):
        """Uma experiência: os nós da situação + o nó da ação. Situação↔ação recebe o valor; nós da situação entre si
        ganham um pouco (conceitos que aparecem juntos ficam vizinhos)."""
        sit = [self.no(s) for s in situacao]
        ac = self.no(acao)
        for s in sit:
            self.reforcar(s, ac, valor)
        for i in range(len(sit)):
            for j in range(i + 1, len(sit)):
                self.reforcar(sit[i], sit[j], 0.3)

    # ---------------- usar
    def vizinhos(self, nome):
        for k in self.adj.get(nome, ()):
            p, n = self.arestas[k]
            a, b = k.split("|", 1)
            if a == nome:
                yield b, p, n
            elif b == nome:
                yield a, p, n

    def ativar(self, sementes, passos=2):
        """Espalha energia a partir das sementes. Devolve {nó: energia}."""
        en = {s: 1.0 for s in sementes if s in self.nos}
        borda = dict(en)
        for _ in range(passos):
            novo = {}
            for a, e in borda.items():
                for b, p, n in self.vizinhos(a):
                    conf = 1 - math.exp(-n / 3.0)            # ligação vista poucas vezes passa menos energia
                    novo[b] = novo.get(b, 0.0) + e * p * conf * PERDA
            for b, e in novo.items():
                en[b] = en.get(b, 0.0) + e
            borda = {b: e for b, e in novo.items() if b not in sementes}
        return en

    def sugerir(self, sementes, prefixo):
        """Ação mais acesa com o prefixo (ex.: 'acao:'), com a força e o suporte (vezes vistas)."""
        en = self.ativar(sementes)
        cands = sorted(((e, b) for b, e in en.items() if b.startswith(prefixo)), reverse=True)
        if not cands:
            return None
        e, b = cands[0]
        sup = sum(n for s in sementes for v, p, n in self.vizinhos(s) if v == b)
        return dict(acao=b, energia=round(e, 3), suporte=sup, outras=[(round(x, 3), y) for x, y in cands[1:4]])

    def regras(self, minimo=3, forca=0.5, prefixo="acao:"):
        """Regras que nasceram: ligações fortes (|peso| ≥ forca) e confirmadas (≥ minimo vezes) com um nó de ação."""
        out = []
        for k, (p, n) in self.arestas.items():
            a, b = k.split("|", 1)
            if n < minimo or abs(p) < forca:
                continue
            if b.startswith(prefixo) and not a.startswith(prefixo):
                out.append(dict(se=a, entao=b, peso=p, vezes=n))
            elif a.startswith(prefixo) and not b.startswith(prefixo):
                out.append(dict(se=b, entao=a, peso=p, vezes=n))
        return sorted(out, key=lambda r: -abs(r["peso"]) * math.log1p(r["vezes"]))

    def resumo(self):
        return dict(nos=len(self.nos), arestas=len(self.arestas), regras=len(self.regras()),
                    experiencias=sum(q["n"] for k, q in self.nos.items() if k.startswith("acao:")))

    def dados(self):
        return dict(nos=self.nos, arestas=self.arestas, historico=self.historico[-400:])


def grafo():
    global _G
    with _TRAVA:
        if _G is None:
            try:
                _G = Grafo(json.load(open(ARQ, encoding="utf-8")))
            except Exception:
                _G = Grafo()
        return _G


def salvar():
    g = grafo()
    with _TRAVA:
        r = g.resumo()
        dia = time.strftime("%Y-%m-%d")
        if g.historico and g.historico[-1].get("dia") == dia:
            g.historico[-1].update(r)
        else:
            g.historico.append(dict(dia=dia, **r))
        os.makedirs(os.path.dirname(ARQ), exist_ok=True)
        tmp = ARQ + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(g.dados(), fh, ensure_ascii=False)
        os.replace(tmp, ARQ)


# ---------------- conceitos de um elemento do editor (o que o grafo "vê")
def conceitos(el, img=None):
    """Nós da situação de um elemento: tipo, tamanho, lugar, forma e (com a imagem) brilho e cor."""
    tipo = el.get("tipo") or "?"
    x, y, w, h = (list(el.get("caixa") or [0, 0, 0, 0]) + [0, 0, 0, 0])[:4]
    area = max(0.0, w * h)
    tam = "minusculo" if area < 0.0004 else "pequeno" if area < 0.004 else "medio" if area < 0.04 else "grande"
    cy = y + h / 2
    lugar = "topo" if cy < 0.15 else "rodape" if cy > 0.85 else "meio"
    forma = "largo" if w > 2.5 * h else "alto" if h > 2.5 * w else "quadrado"
    out = ["tipo:" + tipo, "tam:" + tam, "lugar:" + lugar, "forma:" + forma, tipo + "+" + tam]
    if img is not None:
        try:
            H, W = img.shape[:2]
            x0, y0 = max(0, int(x * W)), max(0, int(y * H))
            x1, y1 = min(W, max(x0 + 1, int((x + w) * W))), min(H, max(y0 + 1, int((y + h) * H)))
            p = img[y0:y1, x0:x1].reshape(-1, img.shape[2] if img.ndim == 3 else 1)
            v = float(p.mean())
            out.append("luz:" + ("escura" if v < 70 else "media" if v < 160 else "clara"))
            if img.ndim == 3 and len(p):
                m = p[:, :3].astype(float).mean(0)
                sat = (m.max() - m.min()) / max(1.0, m.max())
                out.append("cor:" + ("cinza" if sat < 0.2 else ["azul", "verde", "vermelho"][int(m.argmax())]))
        except Exception:
            pass
    return out


def aprender_edicao(img, originais, finais):
    """O que a pessoa fez com cada detecção vira experiência: manteve, apagou, escondeu, mudou o tipo, mexeu."""
    g = grafo()
    fin = {e.get("id"): e for e in finais or []}
    n = 0
    with _TRAVA:
        for o in originais or []:
            if o.get("tipo") in ("percurso",):
                continue
            c = conceitos(o, img)
            e = fin.get(o.get("id"))
            if e is None:
                g.experiencia(c, "acao:apagou", 1.0); g.experiencia(c, "acao:manteve", -1.0)
            elif e.get("ignorar") and not o.get("ignorar"):
                g.experiencia(c, "acao:escondeu", 1.0); g.experiencia(c, "acao:manteve", -0.5)
            elif e.get("tipo") != o.get("tipo"):
                g.experiencia(c, "acao:virou:" + str(e.get("tipo")), 1.0); g.experiencia(c, "acao:manteve", -0.5)
            else:
                mexeu = any(abs(a - b) > 0.01 for a, b in zip(o.get("caixa") or [], e.get("caixa") or []))
                g.experiencia(c, "acao:ajustou" if mexeu else "acao:manteve", 1.0)
                if not mexeu:
                    g.experiencia(c, "acao:apagou", -0.4)
            n += 1
        ids_o = {o.get("id") for o in originais or []}
        for e in finais or []:
            if e.get("id") not in ids_o and e.get("tipo") not in ("percurso",):
                g.experiencia(conceitos(e, img), "acao:criou", 1.0); n += 1
    salvar()
    return n


def opiniao(el, img=None):
    """O que o grafo acha que a pessoa faria com esta detecção. {acao, energia, suporte} ou None."""
    g = grafo()
    with _TRAVA:
        return g.sugerir(conceitos(el, img), "acao:")


def aprender_marca(situacao, motor, valor):
    """Marca d'água: situação (força · fundo · traço) → motor. 👍 = +1, sem marcar = 0, 👎 = -1."""
    g = grafo()
    with _TRAVA:
        partes = [p.strip() for p in str(situacao).split("·") if p.strip()]
        g.experiencia(["marca:" + p for p in partes] + ["marca_sit:" + str(situacao)], "motor:" + str(motor), valor)
    salvar()


def relatorio(n=30):
    g = grafo()
    with _TRAVA:
        r = g.resumo()
        regs = g.regras()[:n]
        regs_m = g.regras(minimo=2, forca=0.4, prefixo="motor:")[:n]
        top = sorted(g.nos.items(), key=lambda kv: -kv[1]["n"])[:n]
        return dict(resumo=r, regras=regs, regras_marca=regs_m, nos_mais_usados=[dict(no=k, vezes=v["n"]) for k, v in top],
                    historico=g.historico[-60:], arquivo=ARQ)
