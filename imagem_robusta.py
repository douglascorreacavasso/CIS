# -*- coding: utf-8 -*-
"""LEITOR DE IMAGEM À PROVA DE TUDO (12/11, Douglas): aceita qualquer formato que o OpenCV ou o Pillow leiam
(PNG, JPG, WEBP, BMP, TIFF, GIF, ICO, PPM, JFIF, AVIF/HEIC se o Pillow tiver suporte), arruma o que vem torto e
tenta salvar arquivo levemente corrompido.

  ler(bytes) → (imagem BGR uint8, relatório)
     - lixo antes da assinatura (arquivo "colado" em outro, download com cabeçalho) é cortado
     - JPEG sem o marcador de fim / cortado no meio: lê o que tem; a faixa que faltou (cinza liso) é medida e,
       se for pequena, preenchida com o entorno (marcada como "inventado" no relatório)
     - PNG com bloco estragado (CRC): o Pillow lê em modo tolerante
     - 16 bits, ponto flutuante, cinza, CMYK, com transparência (fundo branco), paleta, várias páginas (1ª)
     - rotação da câmera (EXIF) aplicada
     - SVG: a tela converte no navegador antes de enviar; se chegar aqui, avisa com mensagem clara
"""
import io

import cv2
import numpy as np

ASSINATURAS = [b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF8", b"RIFF", b"BM", b"II*\x00", b"MM\x00*", b"\x00\x00\x01\x00"]
LIMITE_LADO = 12000
# Orçamento de pixels decodificados, distinto do limite de tamanho em bytes.
LIMITE_PIXELS = 36_000_000


def _validar_dimensoes(w, h, limite_pixels=LIMITE_PIXELS):
    # Inteiros NumPy podem transbordar antes da comparação do produto.
    w, h = int(w), int(h)
    if w <= 0 or h <= 0:
        raise ValueError("dimensões de imagem inválidas")
    if w * h > limite_pixels:
        raise ValueError("imagem excede o limite de %d megapixels; reduza uma cópia antes de importar" % (limite_pixels // 1_000_000))


def verificar_cabecalho(b, limite_pixels=LIMITE_PIXELS, exigir=False):
    """Inspeciona dimensões sem carregar pixels; preserva formatos legados quando
    exigir=False. Retorna (largura, altura) ou None se o cabeçalho for ilegível.
    """
    import struct
    import warnings
    if b.startswith(b"\x89PNG\r\n\x1a\n") and len(b) >= 24 and b[12:16] == b"IHDR":
        w, h = struct.unpack(">II", b[16:24])
        _validar_dimensoes(w, h, limite_pixels)
        return w, h
    try:
        from PIL import Image
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(b)) as im:
                w, h = im.size
    except ImportError:
        if exigir:
            raise ValueError("não foi possível validar o cabeçalho da imagem")
        return None
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as ex:
        raise ValueError("imagem excede o limite seguro de dimensões") from ex
    except (OSError, ValueError, SyntaxError):
        if exigir:
            raise ValueError("cabeçalho da imagem inválido ou não reconhecido")
        return None
    _validar_dimensoes(w, h, limite_pixels)
    return w, h


def _normalizar(im):
    """Qualquer profundidade/canais → BGR uint8 (transparência vira fundo branco)."""
    if im is None:
        return None
    if im.dtype != np.uint8:
        f = im.astype(np.float32)
        if im.dtype == np.uint16:
            f /= 257.0
        elif np.issubdtype(im.dtype, np.floating):
            f *= 255.0 if f.max() <= 1.5 else 1.0
        else:
            mx = float(f.max()) or 1.0
            f *= 255.0 / mx if mx > 255 else 1.0
        im = np.clip(f, 0, 255).astype(np.uint8)
    if im.ndim == 2:
        return cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 1:
        return cv2.cvtColor(im[..., 0], cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 2:
        g, a = im[..., 0].astype(np.float32), im[..., 1:2].astype(np.float32) / 255
        return cv2.cvtColor(np.clip(g[..., None] * a + 255 * (1 - a), 0, 255).astype(np.uint8)[..., 0], cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 4:
        a = im[..., 3:4].astype(np.float32) / 255
        return np.clip(im[..., :3].astype(np.float32) * a + 255 * (1 - a), 0, 255).astype(np.uint8)
    return np.ascontiguousarray(im[..., :3])


def _por_cv(b):
    arr = np.frombuffer(b, np.uint8)
    # IMREAD_COLOR já aplica a rotação EXIF; UNCHANGED guarda a transparência e 16 bits
    im = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
    if im is None:
        return None
    if im.ndim == 3 and im.shape[2] == 3 and im.dtype == np.uint8:
        cor = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return cor if cor is not None else im
    if b[:3] == b"\xff\xd8\xff":
        cor = cv2.imdecode(arr, cv2.IMREAD_COLOR)       # JPEG cinza/CMYK: deixa o OpenCV converter e girar
        if cor is not None:
            return cor
    return im


def _por_pil(b):
    try:
        from PIL import Image, ImageFile, ImageOps
    except ImportError:
        return None
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    try:
        try:
            import pillow_heif  # noqa: F401  (HEIC do iPhone, se estiver instalado)
            pillow_heif.register_heif_opener()
        except Exception:
            pass
        p = Image.open(io.BytesIO(b))
        try:
            p.seek(0)
        except Exception:
            pass
        p.load()
        p = ImageOps.exif_transpose(p)
        if p.mode in ("P", "LA", "PA"):
            p = p.convert("RGBA")
        elif p.mode in ("CMYK", "YCbCr", "LAB", "HSV"):
            p = p.convert("RGB")
        elif p.mode in ("I;16", "I;16B", "I;16L", "I"):
            a = np.array(p, np.float32)
            return (a / max(1.0, a.max()) * 255).astype(np.uint8)
        elif p.mode == "F":
            return np.array(p, np.float32)
        elif p.mode == "1":
            p = p.convert("L")
        a = np.array(p)
        if a.ndim == 3 and a.shape[2] == 3:
            return a[..., ::-1].copy()
        if a.ndim == 3 and a.shape[2] == 4:
            return a[..., [2, 1, 0, 3]].copy()
        return a
    except Exception:
        return None


def _consertar_png(b):
    """PNG com bloco de CRC errado ou cortado: refaz os CRCs, para no ponto quebrado e fecha com IEND."""
    import struct
    import zlib
    if not b.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    out, i = [b[:8]], 8
    while i + 8 <= len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        tipo = b[i + 4:i + 8]
        dados = b[i + 8:i + 8 + n]
        if not tipo.isalpha() and len(dados) == n and i + 12 + n <= len(b):
            # nome do bloco estragado: se ainda não veio imagem, é quase sempre o IDAT; senão pula o bloco
            if not any(c[4:8] == b"IDAT" for c in out[1:]):
                tipo = b"IDAT"
            else:
                i += 12 + n
                continue
        if len(dados) < n or not tipo.isalpha():
            if tipo == b"IDAT" and dados:
                out.append(struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF))
            break
        out.append(struct.pack(">I", n) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF))
        i += 12 + n
        if tipo == b"IEND":
            return b"".join(out)
    out.append(struct.pack(">I", 0) + b"IEND" + struct.pack(">I", zlib.crc32(b"IEND") & 0xFFFFFFFF))
    return b"".join(out)


def _cv_com_avisos(b):
    """Lê pelo OpenCV guardando os avisos do decodificador (ex.: 'Corrupt JPEG data'), que saem no stderr do C."""
    import os
    import tempfile
    avisos = ""
    try:
        fd = os.dup(2)
        with tempfile.TemporaryFile(mode="w+b") as tf:
            os.dup2(tf.fileno(), 2)
            try:
                im = _por_cv(b)
            finally:
                os.dup2(fd, 2)
                os.close(fd)
            tf.seek(0)
            avisos = tf.read().decode("utf-8", "replace")
    except Exception:
        im = _por_cv(b)
    return im, avisos


def rupturas(im):
    """JPEG com bytes trocados: a partir do erro, os blocos 8x8 'escorregam' e a cor muda de repente numa linha de
    bloco que atravessa a foto. Devolve a máscara (255) do que está estragado, ou None."""
    L = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) if im.ndim == 3 else im.astype(np.float32)
    H, W = L.shape
    if H < 32:
        return None
    dif = np.abs(np.diff(im.astype(np.float32), axis=0)).mean(2)        # (H-1, W): salto entre a linha y e y+1
    nat = np.median(dif, axis=1)
    base = np.median(nat) + 1.0
    melhor = None
    for y in range(7, H - 1, 8):                                        # só fronteiras de bloco
        d = dif[y]
        largo = d > max(18.0, 6 * base)
        if largo.mean() < 0.35:
            continue
        # o começo do erro: primeiro x de uma corrida longa de saltos fortes
        xs = np.nonzero(largo)[0]
        melhor = (y + 1, int(xs.min()))
        break
    if melhor is None:
        return None
    y0, x0 = melhor
    m = np.zeros((H, W), np.uint8)
    m[y0:, :] = 255
    m[max(0, y0 - 8):y0, x0:] = 255
    return m


def _cortar_lixo(b):
    """Arquivo com bytes estranhos antes da imagem: começa na primeira assinatura conhecida."""
    melhor = None
    for s in ASSINATURAS:
        i = b.find(s, 0, 1 << 20)
        if i > 0 and (melhor is None or i < melhor):
            melhor = i
    return b[melhor:] if melhor else None


def _faixa_cinza(im):
    """JPEG cortado: o OpenCV/Pillow completa o que faltou com cinza liso (128) ou repete a última linha."""
    H = im.shape[0]
    g = im.astype(np.int16)
    linhas = 0
    for y in range(H - 1, -1, -1):
        r = g[y]
        if r.std() < 1.0 and (abs(r.mean() - 128) < 3 or (y + 1 < H and np.abs(r - g[y + 1]).max() == 0 and linhas > 0)):
            linhas += 1
        else:
            break
    # repetição exata da última linha boa (Pillow LOAD_TRUNCATED)
    if linhas == 0:
        y = H - 1
        while y > 0 and np.array_equal(g[y], g[y - 1]) and g[y].std() >= 1.0:
            y -= 1
            linhas += 1
        if linhas < 4:
            linhas = 0
    return linhas


def ler(b, nome=""):
    rel = dict(nome=nome, bytes=len(b or b""), consertos=[], avisos=[])
    if not b:
        raise ValueError("arquivo vazio")
    head = b[:512].lstrip().lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in b[:2048].lower()):
        raise ValueError("SVG é desenho vetorial, não foto: abra no navegador e salve como PNG (ou use Ctrl+V de um print)")
    if head.startswith(b"<!doctype html") or head.startswith(b"<html"):
        raise ValueError("isto é uma página da internet (HTML), não uma imagem: abra a imagem sozinha e salve de novo")
    # Validação antes da primeira tentativa de decodificação.
    verificar_cabecalho(b)
    limpo = _cortar_lixo(b)
    avisos_dec = {"t": ""}

    def _sem_prefixo(decodificador):
        verificar_cabecalho(limpo)
        return decodificador(limpo)

    def _cv_primeiro():
        im_, av = _cv_com_avisos(b)
        avisos_dec["t"] = av
        return im_
    tent = [("opencv", _cv_primeiro), ("pillow", lambda: _por_pil(b))]
    png_ok = _consertar_png(b)
    if png_ok and png_ok != b:
        tent += [("PNG consertado (CRC/fim)", lambda: _por_cv(png_ok)), ("PNG consertado + pillow", lambda: _por_pil(png_ok))]
    if limpo:
        tent += [("sem lixo no começo", lambda: _sem_prefixo(_por_cv)), ("sem lixo no começo + pillow", lambda: _sem_prefixo(_por_pil))]
    if b[:3] == b"\xff\xd8\xff" and not b.rstrip(b"\x00").endswith(b"\xff\xd9"):
        tent.append(("JPEG sem fim: fechado", lambda: _por_cv(b + b"\xff\xd9")))
    im = None
    for nome_t, f in tent:
        try:
            im = f()
        except Exception:
            im = None
        if im is not None and im.size:
            if nome_t != "opencv":
                rel["consertos"].append("lido pelo caminho: " + nome_t)
            break
    if im is None:
        raise ValueError("não consegui ler essa imagem (formato desconhecido ou arquivo muito estragado)")
    _validar_dimensoes(im.shape[1], im.shape[0])
    im = _normalizar(im)
    H, W = im.shape[:2]
    if max(H, W) > LIMITE_LADO:
        e = LIMITE_LADO / float(max(H, W))
        im = cv2.resize(im, None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
        rel["avisos"].append("imagem gigante (%dx%d): reduzida para %dx%d" % (W, H, im.shape[1], im.shape[0]))
        H, W = im.shape[:2]
    # corrompida de leve: pedaço final faltando
    faixa = _faixa_cinza(im) if b[:3] == b"\xff\xd8\xff" or rel["consertos"] else 0
    if faixa:
        pc = faixa / float(H)
        if pc <= 0.12:
            m = np.zeros((H, W), np.uint8)
            m[H - faixa:] = 255
            im = cv2.inpaint(im, m, 5, cv2.INPAINT_TELEA)
            rel["consertos"].append("faltavam %d linhas no fim (%.1f%%): preenchidas com o entorno (inventado)" % (faixa, 100 * pc))
            rel["faixa_inventada"] = [H - faixa, H]
        else:
            im = im[:H - faixa]
            rel["avisos"].append("faltavam %.0f%% da imagem no fim do arquivo: cortei a parte que não veio" % (100 * pc))
    # bytes trocados no meio (o decodificador avisou): acha onde a foto 'escorregou' e marca como defeito
    t = avisos_dec["t"].lower()
    if ("corrupt" in t or "premature" in t or "invalid" in t or "bad huffman" in t) and not rel.get("faixa_inventada") and not rel["consertos"]:
        m = rupturas(im)
        if m is not None:
            rel["defeito"] = m
            rel["avisos"].append("o arquivo tem bytes estragados: a partir de %d%% da altura a foto está errada (marcada em amarelo para consertar)"
                                 % int(100 * np.argmax(m.any(1)) / im.shape[0]))
        else:
            rel["avisos"].append("o decodificador avisou de dados estragados, mas a foto parece inteira")
    rel["tamanho"] = [int(im.shape[1]), int(im.shape[0])]
    return im, rel
