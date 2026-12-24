"""Native structural controls for imported DOM. Never copy field values or form actions."""
from html import escape

MAX_OPTIONS = 40
MAX_LABEL = 120

def _text(v):
    return v.strip()[:MAX_LABEL] if isinstance(v,str) else ""

def _options(v):
    if not isinstance(v,list):
        return []
    out=[]
    for item in v[:MAX_OPTIONS]:
        if not isinstance(item,dict):
            continue
        label=_text(item.get("rotulo"))
        if label:
            out.append({"rotulo":label,"desativado":item.get("desativado") is True})
    return out

def metadados(it):
    """Allowlist measured structure; intentionally discard original option values and selected flags."""
    tag=it.get("tag")
    if tag not in ("input","select","textarea"):
        return {}
    return {"tag":tag,"rotulo":_text(it.get("rotulo_campo")),"placeholder":_text(it.get("placeholder_campo")),
            "obrigatorio":it.get("obrigatorio") is True,"desativado":it.get("desativado") is True,
            "somente_leitura":it.get("somente_leitura") is True and tag!="select",
            "multiplo":it.get("multiplo") is True and tag=="select",
            "opcoes":_options(it.get("opcoes_campo")) if tag=="select" else []}

def render_campo(el, cls, estilo, tipo, fiel=False):
    """HTML with native semantics for DOM metadata, byte-compatible fallback for image-only items."""
    label=escape(el.get("texto") or "",quote=True)
    raw=el.get("campo_dom") if el.get("do_site") else None
    if not isinstance(raw,dict):
        # Old snapshots only know the tag through campo_tipo.
        legacy=el.get("campo_tipo") if el.get("do_site") else None
        raw={"tag":legacy} if legacy in ("select","textarea") else {}
    tag=raw.get("tag")
    nlabel=escape(_text(raw.get("rotulo")) or el.get("texto") or "",quote=True)
    placeholder=escape(_text(raw.get("placeholder")),quote=True)
    required=raw.get("obrigatorio") is True
    disabled=raw.get("desativado") is True
    readonly=raw.get("somente_leitura") is True
    multiple=raw.get("multiplo") is True and tag=="select"
    extra=(" required" if required else "")+(" disabled" if disabled else "")+(" readonly" if readonly and tag!="select" else "")+(" multiple" if multiple else "")
    if tag not in ("select","textarea") and not extra and nlabel==label:
        # Existing ordinary text and image-only appearance/output unchanged.
        if fiel:
            return '<input class="%s" type="%s" aria-label="%s" style="%s">'%(cls,tipo,label,estilo)
        return '<input class="%s" type="%s" placeholder="%s" aria-label="%s" style="%s">'%(cls,tipo,label,label,estilo)
    cls=escape(cls+" campo-dom",quote=True)
    style=escape(estilo,quote=True)
    if tag=="select":
        # Local identifiers only. Explicit blank initial option, never source's selected option.
        opts=[] if multiple else ['<option value="" selected%s>Selecione…</option>' % (" disabled" if required else "")]
        for i,o in enumerate(_options(raw.get("opcoes")),1):
            opts.append('<option value="cis-option-%d"%s>%s</option>'%(i," disabled" if o["desativado"] else "",escape(o["rotulo"])))
        return '<select class="%s" aria-label="%s" style="%s"%s>%s</select>'%(cls,nlabel,style,extra,"".join(opts))
    # No initial text or value, even if it existed in the imported page.
    ph=' placeholder="%s"'%placeholder if placeholder or (not fiel and tag!="textarea") else ""
    if tag=="textarea":
        return '<textarea class="%s" aria-label="%s" style="%s"%s%s></textarea>'%(cls,nlabel,style,ph,extra)
    return '<input class="%s" type="%s" aria-label="%s" style="%s"%s%s>'%(cls,escape(tipo,quote=True),nlabel,style,ph,extra)


def geometria_fiel_dom(el, caixa, sprite):
    """Native measured control hit box within the padded faithful sprite."""
    from math import isfinite
    raw = el.get("campo_dom") if el.get("do_site") else None
    if not isinstance(raw, dict) or raw.get("tag") not in ("input", "select", "textarea"):
        return ""
    try:
        x, y, w, h = map(float, caixa)
        sx, sy, sw, sh = map(float, sprite)
        if not all(isfinite(v) for v in (x,y,w,h,sx,sy,sw,sh)) or min(w,h,sw,sh)<=0:
            return ""
        l=max(0.0,min(1.0,(x-sx)/sw));t=max(0.0,min(1.0,(y-sy)/sh))
        r=max(0.0,min(1.0,(x+w-sx)/sw));b=max(0.0,min(1.0,(y+h-sy)/sh))
        if r<=l or b<=t:
            return ""
        return ";left:%.4f%%;top:%.4f%%;width:%.4f%%;height:%.4f%%;right:auto;bottom:auto;box-sizing:border-box;padding:0 .45em" % (l*100,t*100,(r-l)*100,(b-t)*100)
    except (TypeError,ValueError,OverflowError):
        return ""
