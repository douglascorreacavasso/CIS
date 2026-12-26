# -*- coding: utf-8 -*-
"""Rotas da área "Remoção de marca d'água" (12/11). Cada sessão guarda as fotos em saidas/_marca/<sessao>/:
  NN.png (original, nunca muda) · NN_limpa.png (resultado escolhido) · NN_<motor>.png (cada candidato)
  NN_conf.png (mapa de confiança) · NN.json (marca, medidas do auditor, escolha)
"""
import json
import os
import re
import time
import hashlib
import tempfile
import threading

import cv2
import numpy as np

import carimbo as CB
import cena as CE
import marca_dagua as MD
import oficina_marca as OF
import receitas_marca as RM
import restaurador as RS
import retoque_marca as RT
import biblioteca_carimbos as BIB
from caminhos_cis import SAIDAS

RAIZ = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(SAIDAS, "_marca")
# Uma instância do servidor: serializa a alocação dos originais.
_ENVIO_TRAVA = threading.Lock()
_OPERACAO_TRAVA = threading.Lock()
_LIMITE_ENVIO = 40 * 1024 * 1024


def _pasta(sessao):
    s = re.sub(r"[^A-Za-z0-9_-]", "", str(sessao or ""))[:40]
    if not s:
        s = time.strftime("%Y%m%d_%H%M%S")
    p = os.path.join(BASE, s)
    os.makedirs(p, exist_ok=True)
    return s, p


def _url(s, nome):
    return "/saidas/_marca/%s/%s?t=%d" % (s, nome, int(time.time() * 1000))


def _foto(p, idx):
    im = cv2.imread(os.path.join(p, "%02d.png" % int(idx)))
    if im is None:
        raise ValueError("foto %s não encontrada" % idx)
    return im


def _mascara(dados, chave, forma):
    """Uma proteção inválida não pode ser interpretada como ausência de proteção."""
    import imagem_robusta as IR
    valor = dados.get(chave)
    if valor is None or valor == "":
        return np.zeros(forma, np.uint8)
    try:
        bruto = _decodificar_envio(valor)
        w, h = IR.verificar_cabecalho(bruto, exigir=True)
        m = cv2.imdecode(np.frombuffer(bruto, np.uint8), cv2.IMREAD_UNCHANGED)
        if m is None or not m.size or m.shape[:2] not in ((h,w),(w,h)):
            raise ValueError("máscara ilegível ou dimensões incompatíveis")
        IR._validar_dimensoes(m.shape[1], m.shape[0])
        if m.dtype not in (np.uint8, np.uint16):
            raise ValueError("profundidade de máscara inválida")
        if m.ndim == 3:
            m = m[..., 3] if m.shape[2] == 4 else m.max(2)
        if m.ndim != 2:
            raise ValueError("formato de máscara inválido")
        # O canvas pode ter outra resolução: manter o contrato de vizinho próximo.
        if m.shape != forma:
            m = cv2.resize(m, (forma[1], forma[0]), interpolation=cv2.INTER_NEAREST)
        limiar = 20 * 257 if m.dtype == np.uint16 else 20
        return ((m > limiar) * 255).astype(np.uint8)
    except (ValueError, cv2.error, TypeError) as ex:
        raise ValueError("máscara %s inválida: %s" % (chave, ex)) from ex


def _gravar_bytes(arq, dados, novo=False):
    """Grava ao lado do destino e publica somente depois de fechar e sincronizar.
    novo=True recusa substituir um arquivo existente; o chamador deve serializar
    a reserva do nome (a trava de envio cobre uma instância do servidor).
    """
    if novo and os.path.lexists(arq):
        raise FileExistsError(arq)
    pasta = os.path.dirname(os.path.abspath(arq))
    fd, tmp = tempfile.mkstemp(prefix=".cis-", suffix=".tmp", dir=pasta)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(dados)
            fh.flush()
            os.fsync(fh.fileno())
        if novo and os.path.lexists(arq):
            raise FileExistsError(arq)
        os.replace(tmp, arq)
    finally:
        if os.path.lexists(tmp):
            os.unlink(tmp)


def _gravar_png(arq, im, novo=False):
    """PNG validado e atômico; falha de codificação não altera o destino."""
    if im is None or not isinstance(im, np.ndarray) or not im.size:
        raise ValueError("imagem vazia ou ilegível")
    ok, buf = cv2.imencode(".png", im)
    if not ok:
        raise OSError("não foi possível codificar a imagem PNG")
    dados = buf.tobytes()
    _gravar_bytes(arq, dados, novo=novo)
    return hashlib.sha256(dados).hexdigest()


def _ler_versao(arq, sha):
    with open(arq, "rb") as fh:
        dados = fh.read()
    if hashlib.sha256(dados).hexdigest() != sha:
        raise ValueError("versão histórica corrompida")
    return dados


def _pasta_historico(arq):
    prefixo = os.path.basename(arq).removesuffix("_limpa.png")
    return os.path.join(os.path.dirname(arq), "_historico", prefixo)


def _arquivar_bytes_resultado(arq, dados):
    digest = hashlib.sha256(dados).hexdigest()
    pasta = _pasta_historico(arq)
    os.makedirs(pasta, exist_ok=True)
    destino = os.path.join(pasta, digest + ".png")
    if os.path.isfile(destino):
        # Não aceitar a existência de um nome como prova da integridade da cópia.
        # Os bytes correntes conhecidos permitem reparar uma cópia corrompida.
        try:
            _ler_versao(destino, digest)
        except ValueError:
            _gravar_bytes(destino, dados)
    else:
        _gravar_bytes(destino, dados, novo=True)
    return digest


def _arquivar_resultado(arq):
    """Guarda uma versão local por hash antes de substituir o resultado escolhido.
    A foto original e os arquivos de aprendizagem não são alterados.
    """
    if not os.path.isfile(arq):
        return
    with open(arq, "rb") as fh:
        dados = fh.read()
    return _arquivar_bytes_resultado(arq, dados)


def _gravar_resultado(arq, im):
    """Não sobrescreve a única cópia de um resultado anterior."""
    if not isinstance(im, np.ndarray) or im.dtype != np.uint8 or im.ndim != 3 or im.shape[2] != 3 or not im.size:
        raise ValueError("resultado de restauração inválido")
    _arquivar_resultado(arq)
    return _gravar_png(arq, im)


def _decodificar_envio(valor):
    """Limite de entrada equivalente ao upload por URL, antes de decodificar."""
    import base64
    import binascii
    s = str(valor or "").split(",", 1)[-1]
    if not s:
        raise ValueError("nenhuma imagem enviada")
    if len(s) > ((_LIMITE_ENVIO + 2) // 3) * 4:
        raise ValueError("imagem maior que 40 MB")
    try:
        bruto = base64.b64decode(s, validate=True)
    except (ValueError, binascii.Error) as ex:
        raise ValueError("imagem base64 inválida") from ex
    if not bruto or len(bruto) > _LIMITE_ENVIO:
        raise ValueError("imagem vazia ou maior que 40 MB")
    return bruto


def _destino_publico(url):
    """Resolve uma única vez por salto; somente destinos HTTP(S) públicos."""
    import ipaddress
    import socket
    from urllib.parse import urlsplit
    try:
        u = urlsplit(url)
        host = u.hostname
        porta = u.port or (443 if u.scheme == "https" else 80)
        if (u.scheme not in ("http", "https") or not host or u.username is not None
                or u.password is not None or porta != (443 if u.scheme == "https" else 80)
                or "%" in host or any(ord(ch) < 33 for ch in url)):
            raise ValueError("link inválido ou porta não permitida")
        host = host.encode("idna").decode("ascii")
        respostas = socket.getaddrinfo(host, porta, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError, ValueError) as ex:
        raise ValueError("endereço de imagem inválido ou indisponível") from ex
    ips = []
    for resposta in respostas:
        ip = ipaddress.ip_address(resposta[4][0])
        efetivo = ip.ipv4_mapped if ip.version == 6 and ip.ipv4_mapped else ip
        if not efetivo.is_global or efetivo.is_multicast or efetivo.is_reserved:
            raise ValueError("o endereço da imagem deve ser público")
        if ip.version == 6 and (ip.sixtofour or ip.teredo or ip in ipaddress.ip_network("64:ff9b::/96") or ip in ipaddress.ip_network("64:ff9b:1::/48")):
            raise ValueError("endereço de transição IPv6 não permitido")
        ips.append(str(ip))
    if not ips:
        raise ValueError("endereço da imagem não encontrado")
    return u, host, porta, tuple(dict.fromkeys(ips))


def _baixar_imagem_publica(url):
    """Download limitado, sem proxy, cookies ou credenciais, com TLS validado.
    O socket conecta ao IP já validado: não há uma segunda resolução do host.
    Cada redirecionamento passa novamente pela política de destino.
    """
    import http.client
    import socket
    import ssl
    from urllib.parse import urljoin, quote
    prazo = time.monotonic() + 30
    atual = str(url)
    for salto in range(6):
        u, host, porta, ips = _destino_publico(atual)
        restante = prazo - time.monotonic()
        if restante <= 0:
            raise TimeoutError("tempo limite de download")
        conn = None
        resposta = None
        ultimo = None
        alvo = quote(u.path or "/", safe="/%:@!$&'()*+,;=-._~")
        if u.query:
            alvo += "?" + quote(u.query, safe="/?%:@!$&'()*+,;=-._~")
        for ip in ips:
            restante = prazo - time.monotonic()
            if restante <= 0:
                raise TimeoutError("tempo limite de download")
            cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
            conn = cls(host, porta, timeout=min(10, restante))
            def conectar(endereco, timeout=None, source_address=None, *, _ip=ip):
                return socket.create_connection((_ip, endereco[1]), timeout, source_address)
            conn._create_connection = conectar
            try:
                conn.request("GET", alvo, headers={"User-Agent": "Mozilla/5.0 CIS", "Accept": "image/*, application/octet-stream", "Accept-Encoding": "identity"})
                resposta = conn.getresponse()
                break
            except (OSError, http.client.HTTPException) as ex:
                ultimo = ex
                conn.close()
        if resposta is None:
            raise ValueError("não foi possível baixar a imagem") from ultimo
        try:
            if resposta.status in (301, 302, 303, 307, 308):
                destino = resposta.getheader("Location")
                if not destino or salto == 5:
                    raise ValueError("redirecionamento de imagem inválido ou excessivo")
                atual = urljoin(atual, destino)
                continue
            if resposta.status != 200:
                raise ValueError("download da imagem retornou HTTP %d" % resposta.status)
            tipo = (resposta.getheader("Content-Type") or "").split(";")[0].strip().lower()
            if tipo and not (tipo.startswith("image/") or tipo == "application/octet-stream"):
                raise ValueError("o link não retornou uma imagem")
            tamanho = resposta.getheader("Content-Length")
            if tamanho is not None:
                n = int(tamanho)
                if n < 0 or n > _LIMITE_ENVIO:
                    raise ValueError("imagem maior que 40 MB ou tamanho inválido")
            bruto = bytearray()
            while True:
                if time.monotonic() >= prazo:
                    raise TimeoutError("tempo limite de download")
                bloco = resposta.read1(min(65536, _LIMITE_ENVIO + 1 - len(bruto)))
                if not bloco:
                    break
                bruto.extend(bloco)
                if len(bruto) > _LIMITE_ENVIO:
                    raise ValueError("imagem maior que 40 MB")
            if not bruto:
                raise ValueError("imagem vazia")
            return bytes(bruto)
        finally:
            resposta.close()
            conn.close()
    raise ValueError("redirecionamentos demais")


def _estado(p, idx):
    a = os.path.join(p, "%02d.json" % int(idx))
    if not os.path.isfile(a):
        return {}
    with open(a, encoding="utf-8") as fh:
        return json.load(fh)


def _gravar_estado(p, idx, e):
    a = os.path.join(p, "%02d.json" % int(idx))
    _gravar_bytes(a, json.dumps(e, ensure_ascii=False).encode("utf-8"))


def _receita(p, s, idx, im, M, base, cands_urls, rel, cor=None, proteger=None, outras=None, carimbo=None, carimbo_pronto=None):
    """(15/11) RECEITAS ENCADEADAS: depois do jeito de sempre, tenta as receitas do livro (passos em ordem, cada um
    sobre o resultado do anterior) e estende enquanto o juiz vir melhora. Só troca o resultado se subir.
    Devolve a foto final (a receita ou a base)."""
    try:
        r = RM.melhorar(im, M, cor=cor, proteger=proteger, outras=outras, carimbo=carimbo, base=base, carimbo_pronto=carimbo_pronto)
    except Exception as ex:               # receita falhar nunca derruba a remoção de sempre
        rel["receita"] = dict(erro=str(ex))
        return base[0]
    if r is None:
        return base[0]
    # (15/11) só fica o que sobe: enquanto a oficina não provar (às cegas) que o juiz acerta, a receita aparece como
    # opção, mas o resultado continua sendo o jeito de sempre
    confia, prova = OF.juiz_confiavel()
    r["prova_juiz"] = prova
    if not confia:
        r["ganhou"] = False
    _gravar_png(os.path.join(p, "%02d_receita.png" % idx), r["J"])
    _gravar_png(os.path.join(p, "%02d_receita_conf.png" % idx), RS.mapa_confianca(r["J"], r["tipo"]))
    cands_urls["receita"] = dict(img=_url(s, "%02d_receita.png" % idx), conf=_url(s, "%02d_receita_conf.png" % idx))
    rel["receita"] = {k: r[k] for k in ("receita", "texto", "nota", "nota_base", "situacao", "ganhou", "juiz_treinado",
                                         "tentadas", "confianca", "segundos", "copias_carimbo", "copias_de_novo", "prova_juiz")}
    rel["receita"]["base"] = base[2]
    e = _estado(p, idx)
    e["receita"] = dict(receita=r["receita"], situacao=r["situacao"])
    try:                                   # (15/11) grafo no formato do cérebro: o uso desta receita nesta foto
        import gep_cis
        e["receita"]["ep"] = gep_cis.episodio(r["receita"], r["situacao"], None, origem="uso_programa",
                                              entrada="foto %s | %s" % (e.get("nome") or idx, r["situacao"]))
    except Exception:
        pass
    _gravar_estado(p, idx, e)
    if r["ganhou"]:
        rel["escolhido"] = "receita"
        rel["ordem"] = ["receita"] + [k for k in rel.get("ordem", []) if k != "receita"]
        rel["confianca"] = r["confianca"]
        return r["J"]
    rel["ordem"] = list(rel.get("ordem", [])) + ["receita"]
    return base[0]


def lista(p):
    # %02d is a minimum width, not a two-digit limit. Ignore derivative files.
    ids = []
    for f in os.listdir(p):
        if re.fullmatch(r"[0-9]{2,}\.png", f) and len(f) <= 16:
            idx = int(f[:-4])
            if f == "%02d.png" % idx and os.path.isfile(os.path.join(p, f)):
                ids.append(idx)
    return sorted(ids)


_AQUECIDO = False


def tratar_serializado(rota, d):
    """Uma operação mutável de cada vez na API de restauração.
    Consultas de estado continuam acessíveis durante a operação.
    Não abrange outros processos nem a oficina de aprendizagem em segundo plano.
    """
    acao = rota.rsplit("/", 1)[-1]
    if acao == "aprendizado" or (acao == "oficina" and "ligar" not in d):
        return tratar(rota, d)
    if not _OPERACAO_TRAVA.acquire(blocking=False):
        raise ValueError("A restauração já está processando outra operação. Tente novamente quando ela terminar.")
    try:
        return tratar(rota, d)
    finally:
        _OPERACAO_TRAVA.release()


def tratar(rota, d):
    global _AQUECIDO
    acao = rota.rsplit("/", 1)[-1]
    # Explicit preview only: own clear repeated marking; never overwrite native result or learn automatically.
    if acao == "previa_branco_r1":
        if d.get("marca_propria") is not True:
            raise ValueError("confirme que a marca e a imagem são suas ou que você tem autorização")
        import candidate_white as CW
        s, p = _pasta(d.get("sessao"))
        idx = int(d.get("idx") or 0)
        if idx < 0:
            raise ValueError("índice de foto inválido")
        im = _foto(p, idx)
        pin = _mascara(d, "pincel", im.shape[:2])
        prot = _mascara(d, "proteger", im.shape[:2])
        pin[prot > 0] = 0
        J, info = CW.limpar(im, pin, prot)
        M = info["mask"]
        if J.shape != im.shape or J.dtype != im.dtype or M.shape != im.shape[:2] or np.any(J[prot > 0] != im[prot > 0]) or np.any(J[~M] != im[~M]):
            raise ValueError("prévia inválida; original e resultado atual preservados")
        if not np.any(J != im):
            return dict(sessao=s, idx=idx, abstencao=True, motivo=info["reason"], estimado=True)
        # Separate files, no write to original, result, learning, history, or accepted output.
        stamp = hashlib.sha256(J.tobytes()).hexdigest()[:16]
        nome = "%02d_branco_r1_%s.png" % (idx, stamp)
        mascara = "%02d_branco_r1_%s_mascara.png" % (idx, stamp)
        _gravar_png(os.path.join(p, nome), J)
        _gravar_png(os.path.join(p, mascara), M.astype(np.uint8)*255)
        return dict(sessao=s, idx=idx, abstencao=False, previa=_url(s,nome), mascara=_url(s,mascara),
                    copias=info["copies"], pixels=int(np.any(J != im, axis=2).sum()), opacos=info["opaque"], estimado=True)
    if acao not in ("oficina", "aprendizado"):
        OF.avisar_uso()                    # você está usando: a oficina interna espera
    OF.iniciar()                           # a oficina interna começa (ou continua) quando a área é usada
    if acao == "oficina":
        if "ligar" in d:
            return OF.ligar(bool(d.get("ligar")))
        return OF.estado()
    if not _AQUECIDO:            # primeira foto: o LaMa começa a carregar por trás, sem segurar o envio
        _AQUECIDO = True
        RS.lama_preaquecer()
    s, p = _pasta(d.get("sessao"))

    if acao == "enviar":
        import imagem_robusta as IR
        if d.get("url"):
            # imagem arrastada de uma página da internet: o servidor baixa (só http/https, até 40 MB)
            u = str(d["url"])
            bruto = _baixar_imagem_publica(u)
            nome = os.path.basename(u.split("?")[0])[:80] or "imagem_da_web"
        else:
            bruto = _decodificar_envio(d.get("imagem"))
            nome = str(d.get("nome") or "foto")[:120]
        im, rel = IR.ler(bruto, nome)
        with _ENVIO_TRAVA:
            ids = lista(p)
            idx = max(ids) + 1 if ids else 0
            sha_original = _gravar_png(os.path.join(p, "%02d.png" % idx), im, novo=True)
        defeito = rel.pop("defeito", None)
        r = dict(sessao=s, idx=idx, url=_url(s, "%02d.png" % idx), w=im.shape[1], h=im.shape[0], nome=nome,
                 lama=RS.lama_presente(), consertos=rel["consertos"], avisos=rel["avisos"])
        if defeito is not None:
            _gravar_png(os.path.join(p, "%02d_defeito_auto.png" % idx), defeito)
            r["defeito"] = _url(s, "%02d_defeito_auto.png" % idx)
        _gravar_estado(p, idx, dict(nome=nome, leitura=rel, sha256_original_png=sha_original,
                                    sha256_entrada=hashlib.sha256(bruto).hexdigest()))
        return r

    idx = int(d.get("idx") or 0)
    if idx < 0:
        raise ValueError("índice de foto inválido")

    if acao == "escanear":
        im = _foto(p, idx)
        pin = _mascara(d, "pincel", im.shape[:2])
        prot = _mascara(d, "proteger", im.shape[:2])
        pin[prot > 0] = 0
        esc = MD.escanear(im, pin, d.get("desligadas") or ())
        _gravar_png(os.path.join(p, "%02d_marca.png" % idx), esc["mascara"])
        _gravar_png(os.path.join(p, "%02d_pincel.png" % idx), pin)
        e = _estado(p, idx); e["desligadas"] = list(d.get("desligadas") or ()); _gravar_estado(p, idx, e)
        _gravar_png(os.path.join(p, "%02d_rot.png" % idx), np.clip(esc.get("rotulos", np.zeros(im.shape[:2], np.int32)), 0, 65535).astype(np.uint16))
        cam = MD.camada_previa(im, esc) if esc["partes"] else (im * 0.55).astype(np.uint8)
        # (13/11) CARIMBO: as pinceladas viram UMA logo; ela é procurada na foto toda; a prévia mostra só a logo
        r_carimbo = None
        arq_cb = os.path.join(p, "%02d_carimbo.npz" % idx)
        if pin.any():
            try:
                ac = CB.achar(im, pin)
            except Exception as ex:          # o carimbo falhar não derruba o escaneamento antigo
                ac = dict(erro=str(ex))
            if not ac.get("erro"):
                CB.guardar(ac, arq_cb)
                cam = CB.previa(im, ac)
                _gravar_png(os.path.join(p, "%02d_logo.png" % idx), CB.figura_carimbo(ac["T"]))
                _gravar_png(os.path.join(p, "%02d_esboco.png" % idx), CE.desenhar(im, ac["esboco"]))
                th, tw = ac["T"].shape
                r_carimbo = dict(logo=_url(s, "%02d_logo.png" % idx), esboco=_url(s, "%02d_esboco.png" % idx),
                                 copias=len(ac["ach"]), tamanho=[int(tw), int(th)], mediana_de=ac["mediana_de"],
                                 clara=ac["clara"], cena=ac["esboco"]["tipo"], planos=len(ac["esboco"]["planos"]),
                                 pinceladas=ac["pinceladas"], segundos=ac["segundos"])
            else:
                r_carimbo = dict(erro=ac["erro"])
        if r_carimbo is None or r_carimbo.get("erro"):
            if os.path.isfile(arq_cb):
                os.replace(arq_cb, arq_cb + ".velho")
        _gravar_png(os.path.join(p, "%02d_camada.png" % idx), cam)
        return dict(sessao=s, idx=idx, partes=esc["partes"], tipo=esc["tipo"], cor=esc["cor"],
                    camada=_url(s, "%02d_camada.png" % idx), opacidade=round(esc.get("opacidade_vista", 0), 2),
                    carimbo=r_carimbo)

    if acao == "remover" and d.get("motor", "carimbo") == "carimbo" and d.get("repetir", True) \
            and os.path.isfile(os.path.join(p, "%02d_carimbo.npz" % idx)):
        # (13/11) tira SÓ o carimbo (a logo achada), desfazendo a camada; fora do desenho da logo nada muda
        im = _foto(p, idx)
        prot = _mascara(d, "proteger", im.shape[:2])
        defe = _mascara(d, "defeito", im.shape[:2])
        ac = CB.carregar(os.path.join(p, "%02d_carimbo.npz" % idx))
        foco = d.get("foco")
        if foco:
            # (13/11, Douglas: passo a passo) varredura inicial SÓ na área isolada: as outras cópias ficam para depois
            import math
            if not isinstance(foco, (list, tuple)) or len(foco) != 4:
                raise ValueError("área isolada inválida")
            fx, fy, fw, fh = [float(v) for v in foco]
            if not all(math.isfinite(v) for v in (fx, fy, fw, fh, fx + fw, fy + fh)) or fw <= 0 or fh <= 0:
                raise ValueError("área isolada inválida")
            h, w = im.shape[:2]
            x0, x1 = max(0, math.floor(fx)), min(w, math.ceil(fx + fw))
            y0, y1 = max(0, math.floor(fy)), min(h, math.ceil(fy + fh))
            if x0 >= x1 or y0 >= y1:
                raise ValueError("área isolada fora da foto")
            # Mesmo quando o motor expande a grade ou usa uma receita global,
            # a varredura de teste não pode modificar pixels fora do retângulo.
            fora = np.ones((h, w), np.uint8) * 255
            fora[y0:y1, x0:x1] = 0
            prot = np.maximum(prot, fora)
            th_, tw_ = ac["T"].shape
            ac["ach"] = [a for a in ac["ach"] if a["x"] < fx + fw and a["x"] + tw_ > fx and a["y"] < fy + fh and a["y"] + th_ > fy] or ac["ach"][:0]
            if not ac["ach"]:
                raise ValueError("a logo não foi achada dentro da área isolada")
        J, info = CB.tirar(im, ac, proteger=prot)
        if not isinstance(J, np.ndarray) or J.shape != im.shape or J.dtype != np.uint8:
            raise ValueError("resultado do carimbo inválido; resultado anterior preservado")
        J = np.where((prot > 0)[..., None], im, J)
        M = info.pop("mascara")
        if not isinstance(M, np.ndarray) or M.shape != im.shape[:2]:
            raise ValueError("máscara do carimbo inválida; resultado anterior preservado")
        M = np.where(M > 0, 255, 0).astype(np.uint8)
        # Incluir também pixels alterados pelos acabamentos fora do molde
        # nominal para que a prévia e o mapa não escondam essas alterações.
        M[np.any(J != im, axis=2)] = 255
        if np.array_equal(J, im) and not (defe[prot == 0] > 0).any():
            raise ValueError("o carimbo não produziu alterações; resultado anterior preservado")
        # A decomposição do carimbo é uma estimativa; sem prova pixel a pixel,
        # não atribuir recuperação exata nem incluir regiões protegidas.
        M[prot > 0] = 0
        _gravar_png(os.path.join(p, "%02d_marca_total.png" % idx), M)
        tipo = np.where(M > 0, RS.ESTIM, 0).astype(np.uint8)
        if defe.any():
            defe[prot > 0] = 0
            outras = [_foto(p, j) for j in lista(p) if j != idx]
            J2, rel2, _ = RS.restaurar(J, defe, proteger=prot, outras=outras,
                                      motores=["particulas", "telea", "ns", "clonagem", "lama", "varias_fotos"])
            if rel2.get("escolhido") is not None:
                alterados = np.any(J2 != J, axis=2) & (prot == 0)
                tipo[alterados] = RS.ESTIM
                J = J2
        _gravar_png(os.path.join(p, "%02d_carimbo.png" % idx), J)
        _gravar_png(os.path.join(p, "%02d_carimbo_conf.png" % idx), RS.mapa_confianca(J, tipo))
        n = int((M > 0).sum())
        reps = [dict(c, nota=c["pct"] / 100.0, cortada=c["parcial"]) for c in info["copias"]]
        rel = dict(escolhido="carimbo", ordem=["carimbo"], aprendeu=True, revisar=[], marca_total=_url(s, "%02d_marca_total.png" % idx),
                   confianca=dict(recuperado=0.0, estimado=1.0 if tipo.any() else 0.0, inventado=0.0),
                   carimbo=dict(copias=len(info["copias"]), forca=[c["forca"] for c in info["copias"]], opacos=info["opacos"],
                                pixels=n, segundos=info["segundos"]))
        urls = {"carimbo": dict(img=_url(s, "%02d_carimbo.png" % idx), conf=_url(s, "%02d_carimbo_conf.png" % idx))}
        e = _estado(p, idx)
        e.update(escolhido="carimbo", automatico="carimbo", repeticoes=reps)
        _gravar_estado(p, idx, e)
        if d.get("receitas", True) and not defe.any():
            # (15/11) receita encadeada: carimbo e depois os outros motores sobre o que sobrou, se o juiz vir melhora
            J = _receita(p, s, idx, im, M, (J, tipo, "carimbo"), urls, rel, proteger=prot, carimbo=ac, carimbo_pronto=(J, M))
            e = _estado(p, idx)
            e.update(escolhido=rel["escolhido"], automatico=rel["escolhido"])
            _gravar_estado(p, idx, e)
        J = np.where((prot > 0)[..., None], im, J)
        rel["pixels_alterados"] = int(np.any(J != im, axis=2).sum())
        if not rel["pixels_alterados"]:
            raise ValueError("nenhuma alteração produzida; resultado anterior preservado")
        aum = int(d.get("aumentar") or 0)
        if aum > 1:
            import superres as SR
            J = SR.aumentar(J, aum)
        _gravar_resultado(os.path.join(p, "%02d_limpa.png" % idx), J)
        return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx), relatorio=rel, repeticoes=reps,
                    candidatos=urls)

    if acao == "remover":
        im = _foto(p, idx)
        M = cv2.imread(os.path.join(p, "%02d_marca.png" % idx), cv2.IMREAD_GRAYSCALE)
        defe = _mascara(d, "defeito", im.shape[:2])
        if (M is None or not M.any()) and not defe.any():
            raise ValueError("escaneie a marca primeiro (passe o pincel por cima dela) ou pinte o defeito (amarelo)")
        if M is None:
            M = np.zeros(im.shape[:2], np.uint8)
        prot = _mascara(d, "proteger", im.shape[:2])
        # o que já foi removido antes continua removido (não perde nada ao rodar de novo):
        # total = (marca de antes que ainda está debaixo do pincel) + marca de agora.
        # Se o pincel foi limpo (para marcar outras coisas), a de antes fica inteira.
        arq_tot = os.path.join(p, "%02d_marca_total.png" % idx)
        antes = cv2.imread(arq_tot, cv2.IMREAD_GRAYSCALE) if os.path.isfile(arq_tot) and not d.get("recomecar") else None
        pin = cv2.imread(os.path.join(p, "%02d_pincel.png" % idx), cv2.IMREAD_GRAYSCALE)
        if antes is not None and antes.shape == M.shape and antes.any():
            if pin is not None and pin.shape == M.shape:
                sob = cv2.dilate(pin, MD._ker(3)) > 0
                arq_c = os.path.join(p, "%02d_copias.png" % idx)
                cop = cv2.imread(arq_c, cv2.IMREAD_GRAYSCALE) if os.path.isfile(arq_c) else None
                if cop is not None and cop.shape == M.shape:
                    sob |= cop > 0
                if (antes[sob] > 0).any():          # borracha tirou parte do pincel: tira junto do que foi removido
                    antes = np.where(sob, antes, 0).astype(np.uint8)
            M = M | antes
        reps = []
        if d.get("repetir", True) and M.any():
            cor = [255, 255, 255] if np.mean(im[M > 0]) > 127 else [0, 0, 0]
            base = cv2.imread(os.path.join(p, "%02d_marca.png" % idx), cv2.IMREAD_GRAYSCALE)
            Mc, reps = MD.todas_as_copias(im, base if base is not None and base.any() else M, cor)
            if Mc.any():
                _gravar_png(os.path.join(p, "%02d_copias.png" % idx), Mc)
            M = M | Mc
        M[prot > 0] = 0
        defe[prot > 0] = 0
        if not M.any() and not defe.any():
            raise ValueError("nenhuma região editável; o resultado anterior foi preservado")
        outras = [_foto(p, j) for j in lista(p) if j != idx]
        if M.any():
            J, rel, cands = RS.restaurar(im, M, proteger=prot, outras=outras)
            if rel.get("escolhido") is None:
                raise ValueError("nenhum motor conseguiu restaurar; resultado anterior preservado")
        else:
            J, rel, cands = im.copy(), dict(escolhido=None), {}
        if defe.any():
            # defeito (arquivo estragado, risco, mancha): não tem camada para tirar; só motores que preenchem
            defe[prot > 0] = 0
            J2, rel2, cands2 = RS.restaurar(J, defe, proteger=prot, outras=outras,
                                            motores=["particulas", "telea", "ns", "clonagem", "lama", "varias_fotos"])
            if rel2.get("escolhido") is None:
                raise ValueError("nenhum motor conseguiu tratar o defeito; resultado anterior preservado")
            if not M.any():
                J, rel, cands = J2, rel2, cands2
            else:
                J = J2
                cands = {k: (np.where((cv2.dilate(defe, MD._ker(4)) > 0)[..., None], J2, v[0]), v[1]) for k, v in cands.items()}
                rel["defeito"] = dict(escolhido=rel2.get("escolhido"), confianca=rel2.get("confianca"))
        urls = {}
        for k, (Jk, tk) in cands.items():
            _gravar_png(os.path.join(p, "%02d_%s.png" % (idx, k)), Jk)
            _gravar_png(os.path.join(p, "%02d_%s_conf.png" % (idx, k)), RS.mapa_confianca(Jk, tk))
            urls[k] = dict(img=_url(s, "%02d_%s.png" % (idx, k)), conf=_url(s, "%02d_%s_conf.png" % (idx, k)))
        if d.get("receitas", True) and M.any() and not defe.any() and rel.get("escolhido") in cands:
            # (15/11) receita encadeada: o motor escolhido é a base; a receita só entra se o juiz disser que sobe
            J = _receita(p, s, idx, im, M, (J, cands[rel["escolhido"]][1], rel["escolhido"]), urls, rel,
                         proteger=prot, outras=outras)
        aum = int(d.get("aumentar") or 0)
        if aum > 1:
            import superres as SR
            J = SR.aumentar(J, aum)
        _gravar_resultado(os.path.join(p, "%02d_limpa.png" % idx), J)
        _gravar_png(arq_tot, M)
        e = _estado(p, idx)
        e.update(medidas=rel.get("medidas"), escolhido=rel.get("escolhido"), automatico=rel.get("escolhido"), repeticoes=reps,
                 situacao=rel.get("situacao"))
        _gravar_estado(p, idx, e)
        rel.pop("medidas", None)
        rel["marca_total"] = _url(s, "%02d_marca_total.png" % idx)
        return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx), candidatos=urls, relatorio=rel, repeticoes=reps)

    if acao in ("historico_resultados", "restaurar_versao"):
        _foto(p, idx)  # só sessões com original válido
        pasta = os.path.join(p, "_historico", "%02d" % idx)
        if acao == "historico_resultados":
            versoes = [dict(sha=f[:-4], bytes=os.path.getsize(os.path.join(pasta, f)),
                            img=_url(s, "_historico/%02d/%s" % (idx, f)))
                       for f in sorted(os.listdir(pasta)) if re.fullmatch(r"[0-9a-f]{64}\.png", f)
                       and os.path.isfile(os.path.join(pasta, f))] if os.path.isdir(pasta) else []
            return dict(sessao=s, idx=idx, versoes=versoes)
        sha = str(d.get("sha") or "")
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError("identificador de versão inválido")
        src = os.path.join(pasta, sha + ".png")
        if not os.path.isfile(src):
            raise ValueError("versão não encontrada")
        dados = _ler_versao(src, sha)
        arq = os.path.join(p, "%02d_limpa.png" % idx)
        _arquivar_resultado(arq)
        _gravar_bytes(arq, dados)
        e = _estado(p, idx)
        e.update(escolhido="historico", versao_restaurada=sha)
        _gravar_estado(p, idx, e)
        return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx), sha=sha)

    if acao == "escolher":
        # a pessoa escolheu o melhor (👍) e/ou recusou outros (👎): vira experiência do seletor
        e = _estado(p, idx)
        k = str(d.get("motor") or "")
        if k and not re.fullmatch(r"[A-Za-z0-9_~-]{1,100}", k):
            raise ValueError("identificador de motor inválido")
        src = os.path.join(p, "%02d_%s.png" % (idx, k))
        if k and not os.path.isfile(src):
            raise ValueError("candidato não encontrado; resultado anterior preservado")
        if k:
            J = cv2.imread(src)
            if J is None:
                raise ValueError("candidato ilegível; resultado anterior preservado")
            aum = int(d.get("aumentar") or 0)
            if aum > 1:
                import superres as SR
                J = SR.aumentar(J, aum)
            _gravar_resultado(os.path.join(p, "%02d_limpa.png" % idx), J)
            e["escolhido"] = k
        # Navegar pelos candidatos não equivale a aprovar um motor.
        # Clientes antigos mantêm o contrato; a interface atual envia ensinar explicitamente.
        if d.get("ensinar") is False:
            _gravar_estado(p, idx, e)
            return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx),
                        aprendizado=False)
        med = dict(e.get("medidas") or {})
        med.update(e.get("medidas_var") or {})
        r = RS.lembrar(med, k or None, d.get("recusados") or [], nota=str(d.get("nota") or "")[:300])
        sit = e.get("situacao") or ""
        rec = e.get("receita") or {}
        import gep_cis
        if k == "receita":
            RM.votar(rec.get("situacao"), rec.get("receita"), True)
            gep_cis.feedback(rec.get("ep"), 1.0, "👍 " + str(d.get("nota") or ""))
        if "receita" in (d.get("recusados") or []):
            RM.votar(rec.get("situacao"), rec.get("receita"), False)
            gep_cis.feedback(rec.get("ep"), 0.0, "👎 tá errado " + str(d.get("nota") or ""))
        # combinações novas do "tá errado" (receita~1..4): o voto vai para a receita delas
        for q, bom in [(k, True)] + [(q, False) for q in (d.get("recusados") or [])]:
            o = (e.get("outras") or {}).get(q)
            if o:
                RM.votar(o.get("situacao"), o.get("receita"), bom)
                gep_cis.episodio(o.get("receita"), o.get("situacao"), 1.0 if bom else 0.0, texto=("👍" if bom else "👎 tá errado"),
                                 origem="douglas_feedback", entrada="foto %s | combinação nova" % (e.get("nome") or idx))
        if k.startswith("camada~"):
            RS.ensinar_variante(sit, k, True)
        for q in d.get("recusados") or []:
            if str(q).startswith("camada~"):
                RS.ensinar_variante(sit, str(q), False)
        _gravar_estado(p, idx, e)
        return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx), experiencias=r["experiencias"], aprendizado=True)

    if acao == "ajustar":
        # 👎: roda a camada com sub-variáveis diferentes (borda, textura, quanto pega) e mostra como novos candidatos
        im = _foto(p, idx)
        M = cv2.imread(os.path.join(p, "%02d_marca_total.png" % idx), cv2.IMREAD_GRAYSCALE)
        if M is None or not M.any():
            raise ValueError("remova a marca uma vez antes de pedir ajustes")
        pin = cv2.imread(os.path.join(p, "%02d_pincel.png" % idx), cv2.IMREAD_GRAYSCALE)
        prot = _mascara(d, "proteger", im.shape[:2])
        e = _estado(p, idx)
        cor = [255, 255, 255] if np.mean(im[M > 0]) > 127 else [0, 0, 0]
        cands, med, sit = RS.variantes(im, M, cor, prot, pin, e.get("desligadas") or ())
        urls = {}
        for k, (Jk, tk) in cands.items():
            nome = k.replace("~", "_")
            _gravar_png(os.path.join(p, "%02d_%s.png" % (idx, k)), Jk)
            _gravar_png(os.path.join(p, "%02d_%s_conf.png" % (idx, nome)), RS.mapa_confianca(Jk, tk))
            urls[k] = dict(img=_url(s, "%02d_%s.png" % (idx, k)), conf=_url(s, "%02d_%s_conf.png" % (idx, nome)))
        e["medidas_var"] = med
        e["situacao"] = sit
        _gravar_estado(p, idx, e)
        return dict(sessao=s, idx=idx, candidatos=urls, situacao=sit)

    if acao == "outras":
        # (15/11) "tá errado": a oficina monta combinações novas (ordem + variáveis) para ESTA foto e mostra as melhores
        im = _foto(p, idx)
        M = cv2.imread(os.path.join(p, "%02d_marca_total.png" % idx), cv2.IMREAD_GRAYSCALE)
        if M is None or not M.any():
            raise ValueError("remova a marca uma vez antes")
        prot = _mascara(d, "proteger", im.shape[:2])
        ac = CB.carregar(os.path.join(p, "%02d_carimbo.npz" % idx)) if os.path.isfile(os.path.join(p, "%02d_carimbo.npz" % idx)) else None
        e = _estado(p, idx)
        atual = (e.get("receita") or {}).get("receita")
        if atual:
            RM.votar((e.get("receita") or {}).get("situacao"), atual, False)
            import gep_cis
            gep_cis.feedback((e.get("receita") or {}).get("ep"), 0.0, "👎 tá errado: pediu outras combinações")
        res = OF.outras(im, M, proteger=prot, carimbo=ac, atual=atual, n=int(d.get("n") or 4))
        urls, outras = {}, {}
        for i, o in enumerate(res, 1):
            k = "receita~%d" % i
            _gravar_png(os.path.join(p, "%02d_%s.png" % (idx, k)), o["J"])
            _gravar_png(os.path.join(p, "%02d_receita_%d_conf.png" % (idx, i)), RS.mapa_confianca(o["J"], o["tipo"]))
            urls[k] = dict(img=_url(s, "%02d_%s.png" % (idx, k)), conf=_url(s, "%02d_receita_%d_conf.png" % (idx, i)),
                           receita=o["receita"], texto=o["texto"], nota=o["nota"])
            outras[k] = dict(receita=o["receita"], situacao=o["situacao"])
        e["outras"] = outras
        _gravar_estado(p, idx, e)
        return dict(sessao=s, idx=idx, candidatos=urls)

    if acao in ("acabamento", "aceitar_acabamento"):
        # Segunda receita independente: somente sobre a imagem final da primeira.
        # Nunca redetecta a marca na foto original e nunca promove uma prévia sozinha.
        _foto(p, idx)
        arq = os.path.join(p, "%02d_limpa.png" % idx)
        if not os.path.isfile(arq):
            raise ValueError("execute a primeira restauração antes do acabamento")
        with open(arq, "rb") as fh:
            dados = fh.read()
        base_sha = hashlib.sha256(dados).hexdigest()
        e = _estado(p, idx)
        if acao == "aceitar_acabamento":
            var = str(d.get("variante") or "")
            ficha = (e.get("acabamento") or {}).get("candidatos", {}).get(var)
            if var not in RT.VARIANTES or not ficha or d.get("base_sha") != base_sha or ficha.get("base_sha") != base_sha:
                raise ValueError("prévia ausente ou desatualizada; gere o acabamento novamente")
            nome = "%02d_acabamento_%s.png" % (idx, var)
            src = os.path.join(p, nome)
            pronto = _ler_versao(src, ficha["sha"])
            if d.get("sha") != ficha["sha"]:
                raise ValueError("prévia desatualizada; gere o acabamento novamente")
            _arquivar_resultado(arq)
            _gravar_bytes(arq, pronto)
            e.pop("acabamento", None)
            e.update(escolhido="acabamento", acabamento_aceito=var, acabamento_sha=ficha["sha"], acabamento_base_sha=base_sha)
            _gravar_estado(p, idx, e)
            return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx),
                        variante=var, aprendizado=False)
        base = cv2.imdecode(np.frombuffer(dados, np.uint8), cv2.IMREAD_COLOR)
        if base is None:
            raise ValueError("resultado anterior ilegível")
        modo = str(d.get("modo") or "marcado")
        if modo == "marcado":
            marc = _mascara(d, "marcas", base.shape[:2])
            variantes = tuple(RT.VARIANTES)
        elif modo == "anterior":
            marc = cv2.imread(os.path.join(p, "%02d_marca_total.png" % idx), cv2.IMREAD_GRAYSCALE)
            if marc is None:
                raise ValueError("não há máscara anterior; marque a região a retocar")
            marc = cv2.resize(marc, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_NEAREST)
            # Sem indicação manual, só a variante conservadora de superfície lisa.
            variantes = ("plano",)
        else:
            raise ValueError("modo de acabamento inválido")
        prot = _mascara(d, "proteger", base.shape[:2])
        marc = np.where((marc > 0) & (prot == 0), 255, 0).astype(np.uint8)
        if not marc.any():
            raise ValueError("nenhuma região de acabamento selecionada")
        permitido = (cv2.dilate(marc, np.ones((3, 3), np.uint8)) > 0) & (prot == 0)
        if permitido.all():
            raise ValueError("o acabamento precisa de referência fora da seleção")
        cands, fichas, diagnostico = {}, {}, {}
        for var in variantes:
            try:
                out, info = RT.retocar(base.copy(), marc > 0, var)
                if not isinstance(out, np.ndarray) or out.shape != base.shape or out.dtype != base.dtype:
                    raise ValueError("resultado incompatível")
                out = np.where(permitido[..., None], out, base)
                n = int(np.any(out != base, axis=2).sum())
                if not n:
                    diagnostico[var] = "sem alterações"
                    continue
                nome = "%02d_acabamento_%s.png" % (idx, var)
                sha = _gravar_png(os.path.join(p, nome), out)
                fichas[var] = dict(base_sha=base_sha, sha=sha)
                cands[var] = dict(img=_url(s, nome), sha=sha, pixels_alterados=n, info=info)
            except Exception as ex:
                diagnostico[var] = str(ex)
        e["acabamento"] = dict(base_sha=base_sha, candidatos=fichas)
        _gravar_estado(p, idx, e)
        return dict(sessao=s, idx=idx, base_sha=base_sha, base=_url(s, "%02d_limpa.png" % idx),
                    candidatos=cands, diagnostico=diagnostico, aplicado=False)

    if acao in ("qualidade", "aceitar_qualidade"):
        import qualidade_foto as QF
        _foto(p, idx)
        arq = os.path.join(p, "%02d_limpa.png" % idx)
        if not os.path.isfile(arq):
            raise ValueError("execute a restauração antes da terceira receita")
        with open(arq, "rb") as fh:
            dados = fh.read()
        base_sha = hashlib.sha256(dados).hexdigest()
        e = _estado(p, idx)
        nome = "%02d_qualidade.png" % idx
        src = os.path.join(p, nome)
        if acao == "aceitar_qualidade":
            ficha = e.get("qualidade_previa") or {}
            if ficha.get("base_sha") != base_sha or d.get("base_sha") != base_sha or d.get("sha") != ficha.get("sha"):
                raise ValueError("prévia de qualidade desatualizada")
            pronto = _ler_versao(src, ficha["sha"])
            _arquivar_resultado(arq)
            _gravar_bytes(arq, pronto)
            e.pop("qualidade_previa", None)
            e.update(escolhido="qualidade", qualidade_aceita=ficha)
            _gravar_estado(p, idx, e)
            return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx), info=ficha["info"])
        if (e.get("qualidade_aceita") or {}).get("sha") == base_sha:
            raise ValueError("a terceira receita já foi aplicada; recupere uma etapa anterior para repetir")
        ficha2 = e.get("acabamento") or {}
        segunda = e.get("acabamento_sha") == base_sha or (ficha2.get("base_sha") == base_sha and not ficha2.get("candidatos"))
        if not segunda and d.get("pular_segunda") is not True:
            raise ValueError("avalie a segunda receita antes da qualidade final")
        base = cv2.imdecode(np.frombuffer(dados, np.uint8), cv2.IMREAD_COLOR)
        if base is None:
            raise ValueError("resultado anterior ilegível")
        fator = d.get("fator", 2)
        prot = _mascara(d, "proteger", base.shape[:2])
        out, info = QF.melhorar(base, fator=fator, proteger=prot, modo=d.get("modo", "classico"))
        info["segunda_etapa"] = "avaliada" if segunda else "ignorada explicitamente"
        sha = _gravar_png(src, out)
        primeira_sha = e.get("acabamento_base_sha") if e.get("acabamento_sha") == base_sha else base_sha
        e["qualidade_previa"] = dict(base_sha=base_sha, sha=sha, info=info, primeira_sha=primeira_sha)
        _gravar_estado(p, idx, e)
        return dict(sessao=s, idx=idx, base_sha=base_sha, sha=sha,
                    base=_url(s, "%02d_limpa.png" % idx), previa=_url(s, nome),
                    info=info, aplicado=False)

    if acao in ("residual", "aceitar_residual"):
        import acabamento_residual as AR
        original = _foto(p, idx)
        arq = os.path.join(p, "%02d_limpa.png" % idx)
        if not os.path.isfile(arq):
            raise ValueError("execute as etapas anteriores")
        with open(arq, "rb") as fh:
            dados = fh.read()
        base_sha = hashlib.sha256(dados).hexdigest()
        e = _estado(p, idx)
        nome = "%02d_residual.png" % idx
        src = os.path.join(p, nome)
        if acao == "aceitar_residual":
            ficha = e.get("residual_previa") or {}
            if ficha.get("base_sha") != base_sha or d.get("base_sha") != base_sha or d.get("sha") != ficha.get("sha"):
                raise ValueError("prévia residual desatualizada")
            pronto = _ler_versao(src, ficha["sha"])
            _arquivar_resultado(arq)
            _gravar_bytes(arq, pronto)
            e.pop("residual_previa", None)
            e.update(escolhido="residual", residual_aceito=ficha)
            _gravar_estado(p, idx, e)
            return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx), info=ficha["info"])
        q = e.get("qualidade_aceita") or {}
        if q.get("sha") != base_sha or not q.get("primeira_sha"):
            raise ValueError("aceite a terceira receita antes da quarta")
        primeira_sha = q["primeira_sha"]
        primeira_bytes = _ler_versao(os.path.join(_pasta_historico(arq), primeira_sha+".png"), primeira_sha)
        primeira = cv2.imdecode(np.frombuffer(primeira_bytes, np.uint8), cv2.IMREAD_COLOR)
        base = cv2.imdecode(np.frombuffer(dados, np.uint8), cv2.IMREAD_COLOR)
        if base is None or primeira is None:
            raise ValueError("referência anterior ilegível")
        prot = _mascara(d, "proteger", base.shape[:2])
        out, info = AR.refinar(base, original, primeira, proteger=prot, modo=d.get("modo", "validado"))
        sha = _gravar_png(src, out)
        e["residual_previa"] = dict(base_sha=base_sha, sha=sha, info=info)
        _gravar_estado(p, idx, e)
        return dict(sessao=s, idx=idx, base_sha=base_sha, sha=sha,
                    base=_url(s, "%02d_limpa.png" % idx), previa=_url(s, nome), info=info, aplicado=False)

    if acao == "retocar":
        # (13/11, Douglas) depois do carimbo: refaz SÓ onde a pessoa marcou ("aqui está diferente"), pelos lados
        im = _foto(p, idx)
        base_arq = os.path.join(p, "%02d_limpa.png" % idx)
        base = cv2.imread(base_arq) if os.path.isfile(base_arq) else im.copy()
        if base is None:
            raise ValueError("resultado anterior ilegível; preserve o original e gere outro resultado")
        # O retoque opera na resolução do resultado, sem reduzir uma versão ampliada.
        marc = _mascara(d, "marcas", base.shape[:2])
        if not marc.any():
            raise ValueError("marque com a caneta onde ficou diferente")
        prot = _mascara(d, "proteger", base.shape[:2])
        marc[prot > 0] = 0
        if not marc.any():
            raise ValueError("a área marcada está totalmente protegida")
        var = str(d.get("variante") or "auto")
        ordem = RT.ordem()
        if var == "auto":
            var = ordem[0]
        if var not in RT.VARIANTES:
            raise ValueError("variante de retoque inválida")
        permitido = (cv2.dilate(marc, np.ones((3, 3), np.uint8)) > 0) & (prot == 0)
        if permitido.all():
            raise ValueError("o retoque precisa de pixels de referência fora da seleção")
        out, info = RT.retocar(base.copy(), marc > 0, var)
        if not isinstance(out, np.ndarray) or out.shape != base.shape or out.dtype != base.dtype:
            raise ValueError("retoque inválido; resultado anterior preservado")
        out = np.where(permitido[..., None], out, base)
        info["pixels_alterados"] = int(np.any(out != base, axis=2).sum())
        nome = "%02d_retoque_%s.png" % (idx, var)
        _gravar_png(os.path.join(p, nome), out)
        aceito = bool(d.get("aceitar", True)) and info["pixels_alterados"] > 0
        e = _estado(p, idx)
        if aceito:
            anterior_sha = _arquivar_resultado(base_arq)
            if anterior_sha is None:
                # Primeira edição: a referência é o original normalizado.
                with open(os.path.join(p, "%02d.png" % idx), "rb") as fh:
                    anterior_sha = _arquivar_bytes_resultado(base_arq, fh.read())
            sha = _gravar_resultado(base_arq, out)
            e["retoque_desfazer_sha"] = sha
            e["retoque_anterior_sha"] = anterior_sha
        e.setdefault("retoques", []).append(dict(variante=var, pixels=int((marc > 0).sum()),
                                                 pixels_alterados=info["pixels_alterados"], aceito=aceito))
        _gravar_estado(p, idx, e)
        return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx if aceito else nome),
                    aceito=aceito, variante=var, ordem=ordem, w=out.shape[1], h=out.shape[0],
                    proxima=[v for v in ordem if v != var], info=info)

    if acao == "desfazer_retoque":
        a = os.path.join(p, "%02d_limpa.png" % idx)
        e = _estado(p, idx)
        anterior = e.get("retoque_anterior_sha")
        esperado = e.get("retoque_desfazer_sha")
        if anterior or esperado:
            if not esperado or not os.path.isfile(a):
                raise ValueError("use o histórico para recuperar uma versão anterior")
            with open(a, "rb") as fh:
                atual = hashlib.sha256(fh.read()).hexdigest()
            if atual != esperado:
                raise ValueError("o resultado mudou depois do retoque; use o histórico")
            if not isinstance(anterior, str) or not re.fullmatch(r"[0-9a-f]{64}", anterior):
                raise ValueError("use o histórico para recuperar uma versão anterior")
            src = os.path.join(_pasta_historico(a), anterior + ".png")
            if not os.path.isfile(src):
                raise ValueError("versão anterior não encontrada; resultado preservado")
            dados = _ler_versao(src, anterior)
            _arquivar_resultado(a)
            _gravar_bytes(a, dados)
            e.pop("retoque_desfazer_sha", None)
            e.pop("retoque_anterior_sha", None)
            _gravar_estado(p, idx, e)
        elif os.path.isfile(a + ".antes_retoque.png"):
            raise ValueError("use o histórico para recuperar uma versão anterior")
        return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx))

    if acao == "nota":
        # bom / mais ou menos / ruim de um retoque: vira a ordem das ferramentas na próxima vez
        r = RT.anotar(str(d.get("variante") or ""), str(d.get("nota") or ""), d.get("situacao") or "")
        return dict(sessao=s, idx=idx, ordem=RT.ordem(), placar=r)

    if acao == "biblioteca":
        return dict(sessao=s, itens=BIB.lista())

    if acao == "biblioteca_procurar":
        im = _foto(p, idx)
        achados = BIB.procurar(im)
        for a in achados:
            nome = "bib_%s.png" % a["id"]
            _gravar_png(os.path.join(p, nome), a.pop("figura"))
            a["logo"] = _url(s, nome)
        return dict(sessao=s, idx=idx, achados=achados)

    if acao == "biblioteca_usar":
        im = _foto(p, idx)
        ac = BIB.usar(im, str(d.get("id") or ""))
        if ac.get("erro"):
            raise ValueError(ac["erro"])
        CB.guardar(ac, os.path.join(p, "%02d_carimbo.npz" % idx))
        _gravar_png(os.path.join(p, "%02d_logo.png" % idx), CB.figura_carimbo(ac["T"]))
        _gravar_png(os.path.join(p, "%02d_camada.png" % idx), CB.previa(im, ac))
        _gravar_png(os.path.join(p, "%02d_esboco.png" % idx), CE.desenhar(im, ac["esboco"]))
        th, tw = ac["T"].shape
        return dict(sessao=s, idx=idx, camada=_url(s, "%02d_camada.png" % idx), partes=[], tipo="logo da biblioteca", cor=None, opacidade=0,
                    carimbo=dict(logo=_url(s, "%02d_logo.png" % idx), esboco=_url(s, "%02d_esboco.png" % idx), copias=len(ac["ach"]),
                                 tamanho=[int(tw), int(th)], mediana_de=0, clara=ac["clara"], cena=ac["esboco"]["tipo"],
                                 planos=len(ac["esboco"]["planos"]), pinceladas=[], segundos=0, da_biblioteca=d.get("id")))

    if acao == "biblioteca_guardar":
        arq = os.path.join(p, "%02d_carimbo.npz" % idx)
        if not os.path.isfile(arq):
            raise ValueError("ainda não há carimbo nesta foto")
        return dict(sessao=s, idx=idx, **BIB.guardar(CB.carregar(arq), str(d.get("nome") or "")))

    if acao == "aprendizado":
        return dict(RS.registro(), arquivo=RS.ARQ_REGISTRO, livro=RM.livro(), oficina=OF.estado())

    if acao == "aumentar":
        import superres as SR
        a = os.path.join(p, "%02d_limpa.png" % idx)
        im = cv2.imread(a) if os.path.isfile(a) else _foto(p, idx)
        modo = str(d.get("modo") or "rede")
        out = SR.aumentar(im, int(d.get("fator") or 2), modo=modo if modo in ("rede", "bordas", "bordas+rede") else "rede")
        _gravar_resultado(a, out)
        return dict(sessao=s, idx=idx, resultado=_url(s, "%02d_limpa.png" % idx), w=out.shape[1], h=out.shape[0],
                    rede=SR.rede() is not None)

    if acao == "galeria":
        # usa a marca da foto base para achar e limpar a mesma marca (inteira ou parcial) em todas as outras
        base = idx
        im0 = _foto(p, base)
        M0 = cv2.imread(os.path.join(p, "%02d_marca.png" % base), cv2.IMREAD_GRAYSCALE)
        if M0 is None or not M0.any():
            raise ValueError("escaneie a marca na foto de exemplo primeiro")
        ids = lista(p)
        fotos = [_foto(p, j) for j in ids]
        mascaras, cons = RS.mascaras_galeria(fotos, ids.index(base), M0)
        prot_b = _mascara(d, "proteger", im0.shape[:2])
        aum = int(d.get("aumentar") or 0)
        saida = []
        for j, im, Mj in zip(ids, fotos, mascaras):
            if not Mj.any():
                saida.append(dict(idx=j, achou=False))
                continue
            prot = cv2.resize(prot_b, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST) if prot_b.any() else None
            outras = [f for k2, f in zip(ids, fotos) if k2 != j]
            J, rel, cands = RS.restaurar(im, Mj, proteger=prot, outras=outras)
            if rel.get("escolhido") is None:
                saida.append(dict(idx=j, achou=False, motivo=rel.get("motivo", "nenhum motor conseguiu")))
                continue
            _gravar_png(os.path.join(p, "%02d_marca.png" % j), Mj)
            for k, (Jk, tk) in cands.items():
                _gravar_png(os.path.join(p, "%02d_%s.png" % (j, k)), Jk)
                _gravar_png(os.path.join(p, "%02d_%s_conf.png" % (j, k)), RS.mapa_confianca(Jk, tk))
            if aum > 1:
                import superres as SR
                J = SR.aumentar(J, aum)
            _gravar_resultado(os.path.join(p, "%02d_limpa.png" % j), J)
            e = _estado(p, j)
            e.update(medidas=rel.get("medidas"), escolhido=rel.get("escolhido"), automatico=rel.get("escolhido"))
            _gravar_estado(p, j, e)
            saida.append(dict(idx=j, achou=True, resultado=_url(s, "%02d_limpa.png" % j), escolhido=rel["escolhido"],
                              confianca=rel["confianca"], revisar=rel["revisar"],
                              candidatos={k: dict(img=_url(s, "%02d_%s.png" % (j, k)), conf=_url(s, "%02d_%s_conf.png" % (j, k))) for k in cands}))
        return dict(sessao=s, fotos=saida, consenso=cons)

    raise ValueError("ação desconhecida: " + acao)
