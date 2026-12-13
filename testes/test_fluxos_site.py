"""Integração real HTTP do CIS: imagem, site importado e página do zero.
Execute em uma cópia de teste com dependências, OCR e navegador instalados.
"""
import base64
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import zipfile

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def data_uri(data, mime):
    return "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")


class FluxosSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        cls.base = "http://127.0.0.1:" + str(port)
        env = dict(os.environ, CIS_SAIDAS_DIR=str(Path(cls.tmp.name) / "saidas"),
                   PORTA_IMAGEM_SITE=str(port), CIS_AUTO_FECHAR="0")
        cls.log = open(Path(cls.tmp.name) / "servidor.log", "w+", encoding="utf-8")
        cls.addClassCleanup(cls.log.close)
        cls.proc = subprocess.Popen([sys.executable, "servidor.py"], cwd=ROOT, env=env,
                                    stdout=cls.log, stderr=subprocess.STDOUT)
        cls.addClassCleanup(cls.encerrar)
        for _ in range(120):
            try:
                if cls.get("/").startswith(b"<!"):
                    return
                # Some versions start with a comment instead of doctype.
                return
            except OSError:
                if cls.proc.poll() is not None:
                    break
                time.sleep(0.5)
        cls.log.seek(0)
        raise RuntimeError("Servidor indisponível: " + cls.log.read()[-4000:])

    @classmethod
    def encerrar(cls):
        if cls.proc.poll() is None:
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
                cls.proc.wait()

    @classmethod
    def get(cls, path):
        with urlopen(cls.base + path, timeout=300) as response:
            return response.read()

    @classmethod
    def post(cls, path, body):
        req = Request(cls.base + path, data=json.dumps(body).encode(),
                      headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=300) as response:
            result = json.load(response)
        if result.get("erro"):
            raise AssertionError(result["erro"])
        return result

    def imagem(self, blank=False):
        im = Image.new("RGB", (640, 480), "#17243b")
        if not blank:
            d = ImageDraw.Draw(im)
            d.rectangle((45, 40, 590, 110), fill="#ffffff")
            d.text((65, 60), "CIS EXEMPLO", fill="#111111")
            d.rounded_rectangle((180, 180, 460, 250), radius=12, fill="#38d6b2")
            d.text((250, 208), "ABRIR", fill="#111111")
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return data_uri(buf.getvalue(), "image/png")

    def conferir_site(self, result):
        self.assertIn("id", result)
        self.assertIn("elementos", result["analise"])
        self.assertNotEqual(result["url"], "about:blank")
        self.assertIn(b"<html", self.get(result["url"]).lower())
        idt = result["id"]
        reaberto = json.loads(self.get("/api/trabalho?id=" + idt))
        self.assertTrue(reaberto["tem_site"])
        with zipfile.ZipFile(io.BytesIO(self.get("/api/exportar?id=" + idt + "&tipo=site"))) as z:
            self.assertIn("index.html", z.namelist())
            self.assertIsNone(z.testzip())
        return idt

    def editar_codigo(self, idt):
        url = "/saidas/" + idt + "/index.html"
        html = self.get(url).decode("utf-8")
        marca = "<!-- CIS_TESTE_EDICAO -->"
        self.assertTrue(self.post("/api/salvar_codigo", {"id": idt, "html": html + marca})["ok"])
        self.assertIn(marca.encode(), self.get(url))
        with zipfile.ZipFile(io.BytesIO(self.get("/api/exportar?id=" + idt + "&tipo=site"))) as z:
            self.assertIn(marca.encode(), z.read("index.html"))

    def test_imagem_site(self):
        body = {"nome": "teste_imagem.png", "imagem": self.imagem(),
                "opcoes": {"usar_visao": False, "variantes": False, "reverificar": False}}
        r = self.post("/api/rascunho", body)
        with self.assertRaises(HTTPError) as err:
            self.get("/api/exportar?id=" + r["id"])
        self.assertEqual(409, err.exception.code)
        j = self.post("/api/analisar", dict(body, id=r["id"]))
        self.assertEqual(r["id"], j["id"])
        self.editar_codigo(self.conferir_site(j))

    def test_site_existente(self):
        html = b'<!doctype html><html><head><title>CIS fixture</title></head><body><h1>Teste local</h1><button>Editar</button></body></html>'
        j = self.post("/api/importar_site", {"nome": "fixture", "arquivos": [
            {"caminho": "index.html", "dados": data_uri(html, "text/html")},
            {"caminho": "assets/app.js", "dados": data_uri(b"console.log(123);", "text/javascript")}],
            "opcoes": {"usar_visao": False, "variantes": False}})
        self.assertGreater(j["importado"]["itens"], 0)
        idt = self.conferir_site(j)
        self.assertEqual(html, self.get("/saidas/" + idt + "/site_original/index.html"))
        self.editar_codigo(idt)
        dados = {"id": idt, "acao": "abrir"}
        fonte = self.post("/api/site_fonte", dados)
        self.assertIn("assets/app.js", fonte["arquivos"])
        original = self.post("/api/site_fonte", dict(dados, acao="ler", arquivo="index.html"))
        self.assertEqual(html.decode(), original["texto"])
        novo = original["texto"].replace("Teste local", "Editado no código original")
        self.assertTrue(self.post("/api/site_fonte", dict(dados, acao="salvar", arquivo="index.html", texto=novo))["ok"])
        self.assertEqual(html, self.get("/saidas/" + idt + "/site_original/index.html"))
        self.assertEqual(novo.encode(), self.get("/api/site_fonte_preview/" + idt + "/index.html"))
        for path in ("/api/site_fonte_preview/" + idt + "/index.html", "/saidas/" + idt + "/site_original/index.html"):
            with urlopen(self.base + path, timeout=30) as res:
                self.assertIn("script-src 'none'", res.headers.get("Content-Security-Policy", ""))
        with zipfile.ZipFile(io.BytesIO(self.get("/api/site_fonte_zip?id=" + idt))) as z:
            self.assertEqual(novo.encode(), z.read("index.html"))
            self.assertEqual(b"console.log(123);", z.read("assets/app.js"))

    def test_do_zero(self):
        body = {"nome": "pagina_do_zero.png", "imagem": self.imagem(True),
                "opcoes": {"variantes": False}, "pagina_em_branco": True}
        r = self.post("/api/rascunho", body)
        j = self.post("/api/analisar", dict(body, id=r["id"]))
        self.assertEqual(r["id"], j["id"])
        self.assertEqual([], j["analise"]["elementos"])
        idt = self.conferir_site(j)
        self.editar_codigo(idt)
        r2 = self.post("/api/rascunho", body)
        self.assertNotEqual(idt, r2["id"])
        with self.assertRaises(HTTPError) as err:
            self.get("/api/exportar_projeto?ids=" + idt + "," + r2["id"])
        self.assertEqual(409, err.exception.code)


if __name__ == "__main__":
    unittest.main()
