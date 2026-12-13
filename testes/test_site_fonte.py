import tempfile
import unittest
from pathlib import Path
import io
import zipfile
import site_fonte as sf


class SiteFonte(unittest.TestCase):
    def test_copia_arquivo_e_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            orig = Path(tmp) / "trabalho" / "site_original"
            orig.mkdir(parents=True)
            (orig / "index.html").write_text("<h1>Original</h1>", encoding="utf-8")
            (orig / "foto.png").write_bytes(b"asset")
            self.assertEqual("index.html", sf.abrir(tmp, "trabalho")["entrada"])
            sf.tratar(tmp, {"id":"trabalho","acao":"salvar","arquivo":"index.html","texto":"<h1>Editado</h1>"})
            self.assertEqual("<h1>Original</h1>", (orig / "index.html").read_text(encoding="utf-8"))
            with zipfile.ZipFile(io.BytesIO(sf.exportar(tmp, "trabalho"))) as z:
                self.assertEqual(b"<h1>Editado</h1>", z.read("index.html"))
                self.assertEqual(b"asset", z.read("foto.png"))
            self.assertEqual("<h1>Editado</h1>", sf.tratar(tmp, {"id":"trabalho","acao":"ler","arquivo":"index.html"})["texto"])
            sf.abrir(tmp, "trabalho")
            self.assertEqual("<h1>Editado</h1>", sf.tratar(tmp, {"id":"trabalho","acao":"ler","arquivo":"index.html"})["texto"])
            for bad in ("../site_original/index.html", "/index.html", "C:/index.html", "a\\..\\index.html"):
                with self.assertRaises(ValueError):
                    sf.arquivo(tmp, "trabalho", bad)
            with self.assertRaises(ValueError):
                sf.abrir(tmp, "../trabalho")
