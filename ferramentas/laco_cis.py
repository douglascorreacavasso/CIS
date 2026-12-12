# -*- coding: utf-8 -*-
"""Laço automático do CIS (Claude, 17/11/2026, infraestrutura) — pedido do doug: "uns 20 críticos por programa tacando pau,
e o programa refazendo e aprendendo até ninguém ter mais nada para reclamar". Usa o MOTOR do VID&A (nucleo\\criticos.py:
Critico/Banca e nucleo\\laco.py: Laco) — não é outro motor.

Para cada página de teste (12, 14, 15, 17, 20 — a 23 é a 20), o CIS gera o site com um jeito de parâmetros, a banca de
20 críticos julga a foto do site contra a imagem original, e SÓ FICA O QUE SOBE. Não altera nenhum arquivo do CIS:
os parâmetros entram por fora (o desenho do meio das esferas, o tamanho mínimo de esfera refeita, as voltas de
calibração, botão da imagem, relâmpagos).

Uso: python laco_cis.py [--ciclos 3] [--horas 1] [--so 12]
Parar com calma: criar  E:\\PROJETOS NERAEL\\01 - CIS\\LACO_CRITICOS\\PARAR.txt
Estado por página: E:\\PROJETOS NERAEL\\01 - CIS\\LACO_CRITICOS\\pagina_NN\\ (estado.json, historico.jsonl, melhor.png)
O melhor site de cada página fica em ...\\saidas\\melhor_pagina_NN\\index.html.
Grafo: cada ciclo vira episódio em E:\\NERAEL_GEP\\cis.gep.sqlite (origem simulacao_propria, nunca douglas_feedback).
"""
import copy
import glob
import json
import os
import shutil
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

CIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDA = r'C:\Users\Douglas\Downloads\VIDA - Criar Videos'
sys.path.insert(0, VIDA)
sys.path.insert(0, CIS)          # o CIS na frente: o VID&A também tem servidor.py
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from nucleo import criticos as CR, laco as LC  # noqa: E402  (motor do VID&A)
import analisador as A  # noqa: E402
import avaliar as AV  # noqa: E402
import calibrar as CAL  # noqa: E402
import gerador as G  # noqa: E402
import vetorizador as VZ  # noqa: E402

PASTA = r'E:\PROJETOS NERAEL\01 - CIS\LACO_CRITICOS'
SAIDAS = os.path.join(PASTA, 'saidas')            # o servidor do laço serve esta pasta em /saidas/
PARAR = os.path.join(PASTA, 'PARAR.txt')
# perfil do Edge PRÓPRIO do laço (17/11: com o mesmo perfil do TEMP que outras cópias do CIS usam, o Edge recusava
# abrir e a foto falhava — "não consegui fotografar o site")
os.makedirs(os.path.join(PASTA, '_tmp'), exist_ok=True)
os.environ['TEMP'] = os.environ['TMP'] = os.path.join(PASTA, '_tmp')
PAGINAS = [12, 14, 15, 17, 20]
# (17/11, doug: "colocar em looping cara-crachá até 98% em toda imagem") --todas: todas as telas do jogo (exemplos do CIS),
# cada volta começa pela página MENOS trabalhada (todas avançam); a análise guardada é refeita quando o analisador muda
VERSAO_ANALISE = None


def _versao_analise():
    import hashlib
    h = hashlib.md5()
    for f in ("analisador.py", "revisar_analise.py", "identificar_ui.py", "herdar_efeitos.py"):
        try:
            h.update(open(os.path.join(CIS, f), "rb").read())
        except OSError:
            pass
    return h.hexdigest()[:12]

try:
    sys.path.insert(0, r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\FABRICA_REGRAS_V1\DESTILACAO_PAGINADA_V1')
    import paginacao
    paginacao.limitar(os.getpid(), 3)
except Exception:
    pass

ESPACO = {
    'ate': ('real', 0.78, 0.95),           # até onde vai o desenho do meio da esfera (fração do raio)
    'ganho': ('real', 0.6, 1.6),           # opacidade do desenho do meio (multiplica o alpha medido)
    'gama': ('real', 0.6, 1.6),            # curva do alpha (abaixo de 1 = traço mais cheio)
    'r_v4': ('real', 0.022, 0.045),        # tamanho mínimo de esfera refeita (fração da largura)
    'voltas': ('inteiro', 0, 3),           # voltas de calibração por mimetismo
    'botao_da_imagem': ('bool',),          # botão = desenho da imagem + área clicável
    'relampagos': ('bool',),
}
BASE = {'ate': 0.86, 'ganho': 1.0, 'gama': 1.0, 'r_v4': 0.03, 'voltas': 2, 'botao_da_imagem': True, 'relampagos': True}


# ------------------------------------------------------------------ servidor próprio (não usa a porta do CIS)
def subir_servidor():
    os.makedirs(SAIDAS, exist_ok=True)
    h = partial(SimpleHTTPRequestHandler, directory=PASTA)
    h.log_message = lambda *a, **k: None
    srv = ThreadingHTTPServer(('127.0.0.1', 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://127.0.0.1:%d' % srv.server_address[1]


# ------------------------------------------------------------------ parâmetros entram por fora (sem mudar o CIS)
_alfa_original = VZ.alfa_desenho_central


def aplicar_params(p):
    def alfa(img, cx, cy, r, rb, ate=0.86):
        a = _alfa_original(img, cx, cy, r, rb, ate=float(p['ate']))
        return np.clip(np.power(np.clip(a, 0, 1), float(p['gama'])) * float(p['ganho']), 0, 1).astype(np.float32)
    VZ.alfa_desenho_central = alfa
    G.R_V4 = float(p['r_v4'])


# ------------------------------------------------------------------ os 20 críticos de site
def _ssim(a, b):
    if a.size == 0 or b.size == 0 or min(a.shape[:2]) < 8:
        return 1.0
    return CR.ssim(a, b)


def _nit(q):
    if q.size == 0 or min(q.shape[:2]) < 5:
        return 0.0
    return float(cv2.Laplacian(cv2.cvtColor(q, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())


def _caixas(an, tipos, W, H, fator=1.0):
    out = []
    for e in an.get('elementos', []):
        if e.get('tipo') in tipos and not e.get('ignorar'):
            x, y, w, h = e['caixa']
            cx, cy = x + w / 2, y + h / 2
            w, h = w * fator, h * fator
            out.append((max(0, int((cx - w / 2) * W)), max(0, int((cy - h / 2) * H)), min(W, int((cx + w / 2) * W)), min(H, int((cy + h / 2) * H)), e))
    return out


def _media_ssim(s, a, caixas):
    v = [_ssim(s['site'][y0:y1, x0:x1], a['orig'][y0:y1, x0:x1]) for x0, y0, x1, y1, _ in caixas if x1 - x0 > 8 and y1 - y0 > 8]
    return (float(np.mean(v)), len(v)) if v else (1.0, 0)


def c_aparencia(s, a, ctx):
    v = s['av'].get('visual_sem_texto', s['av'].get('visual', 0))
    return v, f'aparência geral (SSIM sem o texto) {v:.3f}'


def c_pixels(s, a, ctx):
    v = s['av'].get('pixels_iguais', 0)
    return v, f'{v * 100:.1f}% dos pixels iguais à imagem'


def c_cor(s, a, ctx):
    de = s['av'].get('cor_delta_e', 30)
    return max(0, 1 - de / 12), f'cor: ΔE2000 médio {de:.2f}' + (' (dá para ver)' if de > 3 else '')


def c_texto(s, a, ctx):
    v = s['av'].get('texto')
    return (1.0, 'sem texto para ler') if v is None else (v, f'texto lido igual em {v * 100:.0f}%')


def c_blocos(s, a, ctx):
    v = s['av'].get('blocos_texto')
    return (1.0, 'sem blocos de texto') if v is None else (v, f'{v * 100:.0f}% dos blocos de texto achados no lugar')


def c_posicao(s, a, ctx):
    v = s['av'].get('posicao')
    return (1.0, 'sem texto') if v is None else (v, f'posição do texto {v * 100:.0f}% certa')


def c_pior_regiao(s, a, ctx):
    pr = s['av'].get('piores_regioes') or [{}]
    e = float(pr[0].get('erro', 0))
    p = pr[0]
    return max(0, 1 - e * 1.6), f'pior pedaço da tela erra {e:.2f} (x {p.get("x")}, y {p.get("y")})'


def c_esferas(s, a, ctx):
    v, n = _media_ssim(s, a, _caixas(s['an'], ('esfera',), s['W'], s['H'], 0.75))
    return v, f'esferas parecidas em {v * 100:.0f}% ({n} esferas)'


def c_desenho_nitido(s, a, ctx):
    """o desenho do meio da esfera não pode ficar borrado (pedido do doug: 'o desenho do centro é superior')."""
    rs = []
    for x0, y0, x1, y1, e in _caixas(s['an'], ('esfera',), s['W'], s['H'], 0.5):
        if not e.get('v4'):
            continue
        no, ns = _nit(a['orig'][y0:y1, x0:x1]), _nit(s['site'][y0:y1, x0:x1])
        if no > 5:
            rs.append(min(1.0, ns / no))
    if not rs:
        return 1.0, 'sem esfera refeita'
    v = float(np.min(rs))
    return v, 'desenho do meio da esfera borrado' + f' (nitidez {v:.2f}x a da imagem na pior)' if v < 0.8 else f'desenho do meio nítido ({v:.2f}x)'


def c_botoes(s, a, ctx):
    v, n = _media_ssim(s, a, _caixas(s['an'], ('botao', 'botao_icone'), s['W'], s['H']))
    return v, f'botões parecidos em {v * 100:.0f}% ({n} botões)'


def c_icone_botao(s, a, ctx):
    rs = []
    for x0, y0, x1, y1, e in _caixas(s['an'], ('botao',), s['W'], s['H']):
        xi = x0 + int((x1 - x0) * 0.32)
        no, ns = _nit(a['orig'][y0:y1, x0:xi]), _nit(s['site'][y0:y1, x0:xi])
        if no > 5:
            rs.append(min(1.0, ns / no))
    if not rs:
        return 1.0, 'sem ícone de botão'
    v = float(np.min(rs))
    return v, ('ícone do botão borrado/pixelado' if v < 0.8 else 'ícones dos botões nítidos') + f' (pior {v:.2f}x)'


def c_textos(s, a, ctx):
    v, n = _media_ssim(s, a, _caixas(s['an'], ('texto',), s['W'], s['H']))
    return v, f'textos parecidos em {v * 100:.0f}% ({n} textos)'


def c_marcas_doug(s, a, ctx):
    """os lugares que o doug marcou como errados (✏️ marcar erro) têm de ficar iguais à imagem."""
    cx = ctx.get('marcas') or []
    if not cx:
        return 1.0, 'sem marcações do doug nesta imagem'
    v = [_ssim(s['site'][int(y * s['H']):int((y + h) * s['H']), int(x * s['W']):int((x + w) * s['W'])],
               a['orig'][int(y * s['H']):int((y + h) * s['H']), int(x * s['W']):int((x + w) * s['W'])]) for x, y, w, h in cx]
    m = float(np.min(v))
    return m, f'nos {len(cx)} lugares que o doug marcou: pior {m:.2f}'


def c_borrao(s, a, ctx):
    """pedaços onde o site é bem menos nítido que a imagem (o 'efeito borrado')."""
    H, W = s['H'], s['W']
    ruins, tot = 0, 0
    for j in range(9):
        for i in range(16):
            y0, y1, x0, x1 = j * H // 9, (j + 1) * H // 9, i * W // 16, (i + 1) * W // 16
            no = _nit(a['orig'][y0:y1, x0:x1])
            if no < 30:
                continue
            tot += 1
            if _nit(s['site'][y0:y1, x0:x1]) < 0.6 * no:
                ruins += 1
    v = 1 - ruins / max(1, tot)
    return v, f'{ruins} de {tot} pedaços mais borrados que a imagem' if ruins else 'nada borrado'


def c_placa(s, a, ctx):
    """quadrado/placa que não existe na imagem (recorte que ficou aparecendo)."""
    go = cv2.Canny(cv2.cvtColor(a['orig'], cv2.COLOR_BGR2GRAY), 80, 160)
    gs = cv2.Canny(cv2.cvtColor(s['site'], cv2.COLOR_BGR2GRAY), 80, 160)
    novo = cv2.bitwise_and(gs, cv2.bitwise_not(cv2.dilate(go, np.ones((5, 5), np.uint8))))
    linhas = cv2.HoughLinesP(novo, 1, np.pi / 2, 40, minLineLength=max(25, s['W'] // 40), maxLineGap=2)
    n = 0 if linhas is None else len(linhas)
    return max(0, 1 - n / 12), f'{n} bordas retas que a imagem não tem (placa/recorte aparecendo)' if n else 'sem placa sobrando'


def c_brilho(s, a, ctx):
    d = abs(float(s['site'].mean()) - float(a['orig'].mean()))
    return max(0, 1 - d / 20), f'brilho {"mais escuro" if s["site"].mean() < a["orig"].mean() else "mais claro"} em {d:.1f}'


def c_contraste(s, a, ctx):
    r = float(s['site'].std()) / max(1, float(a['orig'].std()))
    return min(r, 1 / max(r, 1e-6)), f'contraste {r:.2f}x o da imagem'


def c_paleta(s, a, ctx):
    hs = [cv2.normalize(cv2.calcHist([cv2.cvtColor(q, cv2.COLOR_BGR2HSV)], [0, 1], None, [18, 8], [0, 180, 0, 256]), None, 1, 0, cv2.NORM_L1)
          for q in (s['site'], a['orig'])]
    v = 1 - cv2.compareHist(hs[0], hs[1], cv2.HISTCMP_BHATTACHARYYA)
    return v, f'paleta parecida em {v * 100:.0f}%'


def c_fundo(s, a, ctx):
    """o fundo (fora dos objetos) tem de ficar igual: nada inventado nem apagado."""
    m = np.ones((s['H'], s['W']), bool)
    for x0, y0, x1, y1, _ in _caixas(s['an'], ('esfera', 'botao', 'botao_icone', 'texto', 'campo', 'seta', 'particula'), s['W'], s['H'], 1.3):
        m[y0:y1, x0:x1] = False
    if m.sum() < 100:
        return 1.0, 'sem fundo livre'
    d = float(np.abs(s['site'].astype(np.int16) - a['orig'].astype(np.int16)).max(axis=2)[m].mean())
    return max(0, 1 - d / 25), f'fundo fora dos objetos difere {d:.1f} em média'


def c_clicaveis(s, a, ctx):
    nb = len(_caixas(s['an'], ('botao',), s['W'], s['H']))
    if s.get('html') is None:
        return 1.0, 'a imagem em si (calibração) não tem html'
    nc = s['html'].count('data-clicavel')
    if nb == 0:
        return 1.0, 'sem botão na imagem'
    return min(1.0, nc / nb), f'{nc} áreas clicáveis para {nb} botões'


CRITICOS = [CR.Critico(n, f, p) for n, f, p in (
    ('aparência geral', c_aparencia, 2.0), ('pixels iguais', c_pixels, 1.0), ('cor', c_cor, 1.0), ('texto lido', c_texto, 1.0),
    ('blocos de texto', c_blocos, 0.7), ('posição do texto', c_posicao, 0.7), ('pior pedaço', c_pior_regiao, 1.5),
    ('esferas', c_esferas, 1.5), ('desenho do meio nítido', c_desenho_nitido, 2.0), ('botões', c_botoes, 1.2),
    ('ícone do botão nítido', c_icone_botao, 1.5), ('textos', c_textos, 1.0), ('marcações do doug', c_marcas_doug, 2.0),
    ('borrão', c_borrao, 1.5), ('placa sobrando', c_placa, 1.2), ('brilho', c_brilho, 0.5), ('contraste', c_contraste, 0.5),
    ('paleta', c_paleta, 0.7), ('fundo intocado', c_fundo, 1.0), ('áreas clicáveis', c_clicaveis, 1.0))]


# ------------------------------------------------------------------ uma página
def marcas_da_imagem(img):
    """caixas que o doug marcou como erro nesta imagem (aprendizado\\apontamentos.jsonl), em fração."""
    try:
        import aprendiz_erros as AE
        h = AE.hash_imagem(img)
    except Exception:
        return []
    arq = os.path.join(CIS, 'aprendizado', 'apontamentos.jsonl')
    out = []
    if os.path.exists(arq):
        for ln in open(arq, encoding='utf-8'):
            try:
                d = json.loads(ln)
            except Exception:
                continue
            if d.get('imagem') == h or d.get('hash') == h:
                out += [m['caixa'] for m in d.get('marcas', []) if m.get('caixa')]
    return out[:40]


def preparar(n):
    from servidor import exemplos
    f = exemplos()[n - 1]
    img = A.ler_imagem(f)
    d = os.path.join(PASTA, 'pagina_%02d' % n)
    os.makedirs(d, exist_ok=True)
    arq = os.path.join(d, 'analise.json')
    ver = _versao_analise()
    an = json.load(open(arq, encoding='utf-8')) if os.path.exists(arq) else None
    if an is not None and (an.get('_versao_analise') or '') == ver:
        pass
    else:
        an = A.analisar(img)
        an['_versao_analise'] = ver
        LC._gravar(arq, an)
    return {'n': n, 'img': img, 'an': an, 'entrada': f, 'marcas': marcas_da_imagem(img)}


def main():
    a = sys.argv
    ciclos = int(a[a.index('--ciclos') + 1]) if '--ciclos' in a else 3
    horas = float(a[a.index('--horas') + 1]) if '--horas' in a else None
    so = int(a[a.index('--so') + 1]) if '--so' in a else None
    os.makedirs(PASTA, exist_ok=True)
    srv, base = subir_servidor()
    banca = CR.Banca(CRITICOS)
    try:
        import gep_cis as GEP
    except Exception:
        GEP = None
    fim = time.time() + horas * 3600 if horas else None
    resumo = []
    paginas = PAGINAS
    if '--todas' in a:
        from servidor import exemplos
        paginas = list(range(1, len(exemplos()) + 1))

    def _ciclos_feitos(n):
        try:
            return json.load(open(os.path.join(PASTA, 'pagina_%02d' % n, 'estado.json'), encoding='utf-8')).get('ciclos', 0)
        except Exception:
            return 0
    paginas = sorted(paginas, key=_ciclos_feitos)          # a menos trabalhada primeiro
    for n in [p for p in paginas if not so or p == so]:
        if os.path.exists(PARAR) or (fim and time.time() > fim):
            break
        prep = preparar(n)
        orig = prep['img']
        W, H = int(prep['an'].get('largura') or orig.shape[1]), int(prep['an'].get('altura') or orig.shape[0])
        orig = cv2.resize(orig, (W, H), interpolation=cv2.INTER_AREA)
        site_dir = os.path.join(SAIDAS, 'tentativa_pagina_%02d' % n)

        def gerar(p, saida, prep=prep, site_dir=site_dir):
            aplicar_params(p)
            shutil.rmtree(site_dir, ignore_errors=True)
            os.makedirs(site_dir)
            shutil.copy(prep['entrada'], os.path.join(site_dir, 'entrada' + os.path.splitext(prep['entrada'])[1].lower()))
            op = dict(modo='misto', relampagos=bool(p['relampagos']), botao_da_imagem=bool(p['botao_da_imagem']), titulo='pagina_%02d' % prep['n'])
            G.gerar_site(prep['img'], copy.deepcopy(prep['an']), site_dir, op)
            if int(p['voltas']) > 0:
                CAL.calibrar(site_dir, base, voltas=int(p['voltas']), log=lambda *x: None)
            an_, o_, site = AV.fotografar_pasta(site_dir, base)
            if site is None:
                raise RuntimeError('não consegui fotografar o site')
            cv2.imwrite(saida, site)
            return saida

        def julgar(art, prep=prep, site_dir=site_dir, orig=orig, W=W, H=H):
            site = cv2.resize(cv2.imread(art), (W, H), interpolation=cv2.INTER_AREA)
            an_ = json.load(open(os.path.join(site_dir, 'analise.json'), encoding='utf-8'))['analise']
            av = AV.avaliar(orig, site, an_, ocr_fn=A.ocr)
            s = {'site': site, 'W': W, 'H': H, 'an': an_, 'av': av, 'html': open(os.path.join(site_dir, 'index.html'), encoding='utf-8').read()}
            j = banca.julgar(s, {'orig': orig}, {'marcas': prep['marcas']})
            j['regua'] = {k: av.get(k) for k in ('nota', 'visual', 'visual_sem_texto', 'cor_delta_e', 'texto', 'blocos_texto', 'posicao')}
            return j

        def registrar(p, j, subiu, prep=prep, site_dir=site_dir):
            if subiu:          # guarda o melhor SITE inteiro (não só a foto)
                dst = os.path.join(SAIDAS, 'melhor_pagina_%02d' % prep['n'])
                shutil.rmtree(dst, ignore_errors=True)
                shutil.copytree(site_dir, dst)
            if GEP is not None:
                try:
                    receita = 'site ate=%.2f ganho=%.2f gama=%.2f r_v4=%.3f voltas=%d botao_img=%s' % (
                        p['ate'], p['ganho'], p['gama'], p['r_v4'], p['voltas'], p['botao_da_imagem'])
                    GEP.episodio(receita, 'pagina_%02d' % prep['n'], j['nota'], (j['criticas'][0]['critica'] if j.get('criticas') else '')[:300],
                                 origem='simulacao_propria')
                except Exception:
                    pass

        # (17/11) calibração da banca: a imagem contra ela mesma tem de dar perto de 1 em todo crítico; quem der menos
        # de 0,95 é régua quebrada para esta página e fica com peso 0 (aparece em banca.quebrados e no RESUMO)
        try:
            av_si = AV.avaliar(orig, orig.copy(), prep['an'].get('analise', prep['an']), ocr_fn=A.ocr)
            alvo_si = {'site': orig, 'orig': orig, 'W': W, 'H': H, 'an': prep['an'].get('analise', prep['an']), 'av': av_si, 'html': None}
            banca.calibrar(alvo_si, {'marcas': prep['marcas']})
        except Exception as ex:
            print('pagina', n, 'calibração da banca falhou:', ex, flush=True)
        quebrados = list(getattr(banca, 'quebrados', []) or [])
        if quebrados:
            print('pagina', n, 'críticos quebrados (peso 0):', [q['critico'] for q in quebrados], flush=True)
        lc = LC.Laco(gerar, julgar, ESPACO, os.path.join(PASTA, 'pagina_%02d' % n), base=BASE, ext='.png', aoregistrar=registrar,
                     meta=0.98, meta_pior=0.9)
        antes = lc.estado['melhor']['nota'] if lc.estado['melhor'] else None
        lc.rodar(ciclos=ciclos, horas=None, parar_se=PARAR, log=lambda m, n=n: print('pagina', n, m, flush=True))
        m = lc.estado['melhor'] or {}
        resumo.append({'pagina': n, 'antes': antes, 'agora': m.get('nota'), 'ciclos_total': lc.estado['ciclos'],
                       'pior': (m.get('criticas') or [{}])[0], 'melhor_site': os.path.join(SAIDAS, 'melhor_pagina_%02d' % n, 'index.html'),
                       'criticos_quebrados': quebrados})
        LC._gravar(os.path.join(PASTA, 'RESUMO.json'), {'atualizado': time.strftime('%Y-%m-%d %H:%M:%S'), 'itens': resumo})
    print('VOLTA COMPLETA', json.dumps(resumo, ensure_ascii=False)[:2000], flush=True)
    srv.shutdown()


if __name__ == '__main__':
    main()
