"""CIS: editor de arquivos do site importado. Preserva site_original."""
import io
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import threading
import zipfile

EDITAVEIS = {".html", ".htm", ".css", ".js", ".mjs", ".json", ".txt", ".xml", ".svg"}
MAX_TEXTO = 2 * 1024 * 1024
TRAVA = threading.RLock()


def _trabalho(saidas, idt):
    if not isinstance(idt, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", idt):
        raise ValueError("Trabalho inválido.")
    p = Path(saidas).resolve() / idt
    if p.is_symlink() or not p.is_dir():
        raise ValueError("Trabalho não encontrado.")
    return p


def _raiz(saidas, idt):
    p = _trabalho(saidas, idt) / "site_editavel"
    if p.is_symlink() or not p.is_dir():
        raise ValueError("Abra os arquivos do site importado primeiro.")
    return p


def _arquivos(raiz):
    for p in sorted(raiz.rglob("*")):
        if p.is_symlink():
            raise ValueError("Links simbólicos não são suportados.")
        if p.is_file():
            yield p


def arquivo(saidas, idt, rel):
    raiz = _raiz(saidas, idt)
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel:
        raise ValueError("Caminho inválido.")
    nome = PurePosixPath(rel)
    if nome.is_absolute() or ".." in nome.parts:
        raise ValueError("Caminho inválido.")
    p = raiz
    for parte in nome.parts:
        p = p / parte
        if p.is_symlink():
            raise ValueError("Links simbólicos não são suportados.")
    if not p.is_file() or os.path.commonpath([p.resolve(), raiz.resolve()]) != str(raiz.resolve()):
        raise ValueError("Arquivo não encontrado.")
    return p


def abrir(saidas, idt):
    with TRAVA:
        trabalho = _trabalho(saidas, idt)
        orig = trabalho / "site_original"
        if orig.is_symlink() or not orig.is_dir():
            raise ValueError("Este trabalho não foi importado de um site.")
        raiz = trabalho / "site_editavel"
        if not raiz.exists():
            list(_arquivos(orig))
            with tempfile.TemporaryDirectory(prefix=".cis_fonte_", dir=trabalho) as tmp:
                copia = Path(tmp) / "copia"
                shutil.copytree(orig, copia)
                os.replace(copia, raiz)
        raiz = _raiz(saidas, idt)
        todos = list(_arquivos(raiz))
        html = sorted((p for p in todos if p.suffix.lower() in (".html", ".htm")),
                      key=lambda p: (p.name.lower() not in ("index.html", "index.htm"), len(p.relative_to(raiz).parts), str(p)))
        if not html:
            raise ValueError("Nenhuma página HTML foi encontrada.")
        return {"entrada": html[0].relative_to(raiz).as_posix(),
                "arquivos": [p.relative_to(raiz).as_posix() for p in todos
                             if p.suffix.lower() in EDITAVEIS and p.stat().st_size <= MAX_TEXTO],
                "total": len(todos)}


def tratar(saidas, d):
    acao, idt = d.get("acao"), d.get("id")
    if acao == "abrir":
        return abrir(saidas, idt)
    with TRAVA:
        p = arquivo(saidas, idt, d.get("arquivo"))
        if p.suffix.lower() not in EDITAVEIS or p.stat().st_size > MAX_TEXTO:
            raise ValueError("Arquivo não editável ou maior que 2 MiB.")
        if acao == "ler":
            try:
                return {"texto": p.read_bytes().decode("utf-8")}
            except UnicodeDecodeError:
                raise ValueError("Arquivo não UTF-8: preservado sem alterações.")
        if acao == "salvar":
            texto = d.get("texto")
            if not isinstance(texto, str) or len(texto.encode("utf-8")) > MAX_TEXTO:
                raise ValueError("Texto inválido ou maior que 2 MiB.")
            fd, tmp = tempfile.mkstemp(prefix=".cis_edicao_", dir=p.parent)
            try:
                with os.fdopen(fd, "wb") as fh:
                    fh.write(texto.encode("utf-8"))
                os.replace(tmp, p)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
            return {"ok": True}
        raise ValueError("Ação desconhecida.")


def exportar(saidas, idt):
    with TRAVA:
        raiz = _raiz(saidas, idt)
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for p in _arquivos(raiz):
                z.write(p, p.relative_to(raiz).as_posix())
        return out.getvalue()
