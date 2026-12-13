import tempfile
import unittest
from pathlib import Path
import base64
import importar_site as imp


class ImportacaoSite(unittest.TestCase):
    def test_preserva_caminhos_e_medidor_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            data = base64.b64encode(b"<html><body>Original</body></html>").decode()
            self.assertEqual(2, imp.salvar_arquivos([
                {"caminho": "index.html", "dados": data},
                {"caminho": "__cis_medir.html", "dados": data}], tmp))
            original = base / "__cis_medir.html"
            cop = Path(imp._com_medidor(str(base / "index.html")))
            self.assertNotEqual(original, cop)
            self.assertIn("cis-medidas", cop.read_text(encoding="utf-8"))
            self.assertEqual(b"<html><body>Original</body></html>", original.read_bytes())

    def test_rejeita_caminhos_invalidos_e_duplicados(self):
        for nome in ("../index.html", "/index.html", "a/../index.html", "C:/index.html", "a//index.html"):
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(ValueError):
                    imp.salvar_arquivos([{"caminho": nome, "dados": "YQ=="}], tmp)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                imp.salvar_arquivos([{"caminho": "index.html", "dados": "YQ=="}] * 2, tmp)
