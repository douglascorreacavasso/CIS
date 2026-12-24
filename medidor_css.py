"""Consultive static CSS inventory. No renderer, network, or mutation."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
import re

MAX_HTML = 4_000_000
MAX_CSS = 500_000
WEIGHTS = {"shadow_layers": 2, "filter_functions": 4, "blur": 3,
           "gradients": 2, "animations": 5, "transforms": 1}
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
PROTECTED = set("a button input select textarea form label option output details summary canvas video audio iframe svg dialog".split())
DECOR_ATTR = {"data-cis-decorative", "aria-hidden", "style", "id", "class"}

def digest(s):
    return sha256(s.encode("utf-8")).hexdigest()

def tokens(s, delimiters):
    """Top-level separators, excluding strings, comments and function arguments.
    Invalid/unbalanced input is rejected as a whole; this is not a CSS validator."""
    start = 0
    depth = 0
    quote = None
    out = []
    i = 0
    masked = list(s)
    while i < len(s):
        c = s[i]
        if quote:
            if c == "\\":
                i += 2
                continue
            if c == quote:
                quote = None
        elif c in "\"'":
            quote = c
        elif c == "\\":
            i += 2
            continue
        elif s[i:i+2] == "/*":
            j = s.find("*/", i+2)
            if j < 0:
                raise ValueError("comment")
            # Preserve token boundary, ignore comment text without changing positions.
            masked[i:j+2] = " "*(j+2-i)
            i = j+2
            continue
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth < 0:
                raise ValueError("parentheses")
        elif depth == 0 and c in delimiters:
            out.append(("".join(masked[start:i]).strip(), c))
            start = i+1
        i += 1
    if quote or depth:
        raise ValueError("unbalanced")
    out.append(("".join(masked[start:]).strip(), ""))
    return out

def declarations(s, stylesheet=False):
    depth = 0
    for part, delim in tokens(s, "{};"):
        if delim == "{":
            if not stylesheet:
                raise ValueError("inline block")
            depth += 1
            continue
        if stylesheet and depth == 0:
            if delim == "}":
                raise ValueError("brace")
            continue
        k, sep, v = part.partition(":")
        if sep and re.fullmatch(r"[a-zA-Z-][a-zA-Z0-9-]*", k.strip()) and v.strip():
            yield k.strip().lower(), v.strip().lower()
        if delim == "}":
            depth -= 1
    if depth:
        raise ValueError("brace")

def counts(p, v):
    # Only count recognized literal candidates. Variables/calc or URL values
    # remain unknown; nothing here constitutes a CSS execution or validity proof.
    v = re.sub(r"\s*!important\s*$", "", v).strip()
    if v in {"none", "initial", "inherit", "unset", "revert", "normal", "0", "0s"}:
        return Counter()
    if re.search(r"\b(?:url|var|env|attr)\s*\(", v) or "\\" in v:
        return Counter()
    # Quoted literals are not CSS functions. Reject entire declaration if present.
    if "'" in v or '"' in v:
        return Counter()
    c = Counter()
    if re.search(r"\(\s*\)", v):
        return c
    if p in {"box-shadow", "text-shadow"}:
        layers = [x for x, _ in tokens(v, ",")]
        # At least x/y offsets (numbers with px/rem etc, or zero).
        c["shadow_layers"] = sum(len(re.findall(r"(?<![\w.#-])-?(?:\d*\.\d+|\d+)(?:px|rem|em|vw|vh|pt|%|\b)", x)) >= 2 for x in layers)
    elif p in {"filter", "backdrop-filter", "-webkit-backdrop-filter"}:
        fs = re.findall(r"\b(blur|brightness|contrast|drop-shadow|grayscale|hue-rotate|invert|opacity|saturate|sepia)\s*\(", v)
        c["filter_functions"] = len(fs)
        c["blur"] = fs.count("blur")
    elif p in {"background", "background-image", "border-image", "border-image-source", "mask-image"}:
        c["gradients"] = len(re.findall(r"\b(?:repeating-)?(?:linear|radial|conic)-gradient\s*\(", v))
    elif p in {"animation", "animation-name"}:
        c["animations"] = sum(bool(x and x != "none" and re.search(r"[a-z]", x)) for x, _ in tokens(v, ","))
    elif p == "transform":
        c["transforms"] = len(re.findall(r"\b(?:matrix(?:3d)?|translate(?:3d|x|y|z)?|rotate(?:3d|x|y|z)?|scale(?:3d|x|y|z)?|skew(?:x|y)?|perspective)\s*\(", v))
    return +c

class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.styles = []
        self.inline = []
        self.decor = []
        self.external = 0
        self.scripts = 0
        self.protected = 0
        self.bad_markup = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        blocked = tag in PROTECTED or any(k in a for k in ("role", "tabindex", "contenteditable", "href")) or any(k.startswith("on") for k in a)
        self.protected += int(blocked)
        for frame in self.stack:
            frame["child"] = True
        if tag == "link" and "stylesheet" in (a.get("rel") or "").lower().split():
            self.external += 1
        if tag == "script":
            self.scripts += 1
        style = a.get("style") or ""
        if style:
            self.inline.append(style)
        frame = {"tag":tag, "candidate":tag in {"div","span","i"} and not blocked
                 and not any(f["blocked"] for f in self.stack)
                 and a.get("aria-hidden")=="true" and a.get("data-cis-decorative")=="true"
                 and len(a)==len(attrs) and set(a)<=DECOR_ATTR and bool(style),
                 "blocked":blocked, "style":style, "child":False, "text":False,
                 "ordinal":len(self.inline)}
        if tag not in VOID:
            self.stack.append(frame)
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)
    def handle_data(self,data):
        if self.stack and self.stack[-1]["tag"]=="style":
            self.styles.append(data)
        if data.strip():
            for frame in self.stack:
                frame["text"]=True
    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1]["tag"]!=tag:
            self.bad_markup=True
            return
        f=self.stack.pop()
        if f["candidate"] and not f["child"] and not f["text"]:
            self.decor.append(f)

def analyze(source, viewport, threshold=40):
    if not isinstance(source,str) or len(source)>MAX_HTML:
        return {"schema":"cis.css.advisor.v1","status":"incomplete","offer_review":False}
    if type(threshold) is not int or not 1<=threshold<=10000:
        threshold=40
    if not isinstance(viewport,(list,tuple)) or len(viewport)!=2 or any(type(n) is not int or not 1<=n<=16384 for n in viewport):
        viewport=None
    elif viewport is not None:
        viewport=list(viewport)
    doc=Document()
    doc.feed(source)
    doc.close()
    aggregate, uniq, repeated = Counter(), Counter(), Counter()
    invalid=0
    css_bytes=sum(map(len,doc.styles+doc.inline))
    if css_bytes>MAX_CSS:
        return {"schema":"cis.css.advisor.v1","status":"incomplete","offer_review":False}
    for styles, sheet in ((doc.styles,True),(doc.inline,False)):
        for style in styles:
            try:
                decl=list(declarations(style,sheet))
                for p,v in decl:
                    co=counts(p,v)
                    if co:
                        signature=digest(p+":"+v)
                        repeated[signature]+=1
                        aggregate.update(co)
                        if repeated[signature]==1:
                            uniq.update(co)
            except ValueError:
                invalid+=1
    score=sum(aggregate[k]*w for k,w in WEIGHTS.items())
    candidates=[]
    if not (doc.bad_markup or doc.stack or invalid or doc.external or doc.scripts or
            any(re.search(r":(?:hover|focus|active|checked|target|has)\b|@(?:media|supports|container|keyframes|import)\b|(?:animation|transition|content)\s*:", s, re.I) for s in doc.styles)):
        for f in doc.decor:
            try:
                decl=list(declarations(f["style"]))
                d=dict(decl)
                # Potential only: unknown selectors, layout, clipping and state
                # require real-browser evidence before any replacement.
                if len(d)!=len(decl) or d.get("pointer-events")!="none" or any(p.startswith(("animation","transition","content")) or p=="backdrop-filter" or re.search(r"\b(?:url|var|env|attr)\s*\(", v) for p,v in decl):
                    continue
                if any(p=="filter" and "drop-shadow" in v for p,v in decl):
                    continue
                if any(counts(p,v) for p,v in decl):
                    candidates.append({"inline_ordinal":f["ordinal"],"style_sha256":digest(f["style"]),"eligibility":"potential_only"})
            except ValueError:
                continue
    css_sha=digest(json.dumps([doc.styles,doc.inline],ensure_ascii=False,separators=(",",":")))
    proposal=None
    # Never claim automatic eligibility, performance, or send any raw source.
    review=score>=threshold
    if review and candidates and viewport:
        proposal={"schema":"prisma.render.review.v1","source_sha256":digest(source),"source_encoding":"utf8-logical-text","css_sha256":css_sha,
                  "viewport":list(viewport),"targets":candidates[:32],"approval_required":True,
                  "browser_validation_required":True,"execute":False}
    return {"schema":"cis.css.advisor.v1","status":"static_estimate",
            "source_sha256":digest(source),"source_encoding":"utf8-logical-text","css_sha256":css_sha,"viewport":viewport,
            "counts":dict(aggregate),"unique_counts":dict(uniq),
            "repeated_effect_declarations":sum(n-1 for n in repeated.values()),
            "score":score,"threshold":threshold,"offer_review":review,
            "protected_elements":doc.protected,"external_stylesheets_unknown":doc.external,
            "script_blocks_unknown":doc.scripts,"invalid_blocks":invalid,
            "markup_uncertain":bool(doc.bad_markup or doc.stack),
            "potential_decorative_targets":len(candidates),"proposal":proposal,
            "note":"Estimativa estática, não é FPS/GPU/pintura. Sem renderização nem alteração da página."}


def revisar_index_final(pasta, anterior=None, viewport=None, threshold=40):
    """Only read the fixed local index; reuse diagnostic if logical hash matches."""
    from pathlib import Path
    try:
        with (Path(pasta) / "index.html").open(encoding="utf-8") as fh:
            source = fh.read(MAX_HTML + 1)
        if len(source) > MAX_HTML:
            raise ValueError("bounded")
        if type(threshold) is not int or not 1 <= threshold <= 10000:
            threshold = 40
        if isinstance(anterior, dict):
            viewport = anterior.get("viewport") or viewport
            if (anterior.get("schema") == "cis.css.advisor.v1" and
                anterior.get("status") == "static_estimate" and
                anterior.get("source_sha256") == digest(source) and
                anterior.get("threshold") == threshold):
                return anterior
        return analyze(source, viewport, threshold)
    except Exception:
        # Consultive diagnostics must never break the existing export response.
        return {"schema":"cis.css.advisor.v1","status":"incomplete","offer_review":False}
