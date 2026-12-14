"""Evidências conservadoras para controles de interfaces claras, escuras e não neon."""
import re
import unicodedata
import numpy as np


def normalizar(texto):
    return " ".join(re.findall(r"[a-z0-9]+", unicodedata.normalize(
        "NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()))


ACOES = {
    "abrir", "salvar", "editar", "enviar", "confirmar", "cancelar", "entrar",
    "comprar", "baixar", "continuar", "comecar", "iniciar", "saiba mais",
    "criar conta", "adicionar ao carrinho", "ver detalhes", "reservar",
    "save", "edit", "send", "submit", "cancel", "confirm", "continue",
    "get started", "learn more", "buy now", "add to cart", "sign in",
    "sign up", "download", "open", "view details", "book now",
}


def botao_plano(img, el):
    """Só protege um botão se texto curto de ação e forma preenchida concordarem.
    A captura não prova o comportamento do botão; a geometria é a evidência."""
    texto = normalizar(el.get("texto"))
    if texto not in ACOES or float(el.get("texto_conf") or 0) < 65:
        return None
    tb = el.get("texto_caixa")
    if not tb or len(tb) != 4:
        return None
    H, W = img.shape[:2]
    x, y, w, h = map(lambda v: int(round(v)), el["caixa"])
    if not (x >= 3 and y >= 3 and x + w <= W - 3 and y + h <= H - 3
            and 18 <= h <= .15 * H and 1.5 <= w / h <= 9 and w <= .65 * W):
        return None
    tx, ty, tw, th = tb
    if not (.20 <= th / h <= .78 and .12 <= tw / w <= .90
            and abs(tx + tw / 2 - x - w / 2) <= .13 * w
            and abs(ty + th / 2 - y - h / 2) <= .18 * h):
        return None
    # Lados centrais (sem letras), evitando que um mero contorno seja preenchimento.
    dx = max(2, int(.08 * w))
    dy = max(2, int(.18 * h))
    x0, x1 = x + dx, x + w - dx
    y0, y1 = y + dy, y + h - dy
    patches = [img[y0:y0+2, x0:x1], img[y1-2:y1, x0:x1],
               img[y0:y1, x0:x0+2], img[y0:y1, x1-2:x1]]
    fora = [img[y-3:y-1, x0:x1], img[y+h+1:y+h+3, x0:x1],
            img[y0:y1, x-3:x-1], img[y0:y1, x+w+1:x+w+3]]
    cores = np.array([np.median(a.reshape(-1, 3), axis=0) for a in patches])
    media = np.median(cores, axis=0)
    uniformidade = float(np.max(np.linalg.norm(cores-media, axis=1)))
    contrastes = [float(np.linalg.norm(media-np.median(a.reshape(-1,3), axis=0))) for a in fora]
    if uniformidade > 20 or sum(v >= 24 for v in contrastes) < 3:
        return None
    return {"contraste_local": round(float(np.median(contrastes)), 1),
            "uniformidade": round(uniformidade, 1), "acao_hipotetica": True}


TIPOS_INPUT = {"email", "password", "tel", "search", "url", "text"}


def tipo_input(el):
    explicito = el.get("tipo_input")
    if isinstance(explicito, str) and explicito in TIPOS_INPUT:
        return explicito
    medido = el.get("campo_tipo")
    if el.get("do_site") and isinstance(medido, str) and medido in TIPOS_INPUT:
        return medido
    t = normalizar(el.get("texto"))
    # Evitar transformar "confirmar e-mail" e outros textos livres em input especial.
    grupos = {
        "email": {"email", "e mail", "seu email", "seu e mail", "your email", "email address", "endereco de e mail"},
        "password": {"senha", "sua senha", "password", "your password", "confirmar senha", "confirm password"},
        "tel": {"telefone", "celular", "seu telefone", "phone", "phone number", "your phone"},
        "search": {"buscar", "pesquisar", "search", "search here", "buscar produtos"},
        "url": {"url", "website", "site", "endereco do site", "your website"},
    }
    return next((k for k, valores in grupos.items() if t in valores), "text")
