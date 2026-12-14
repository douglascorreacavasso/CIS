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


    def test_medidas_recortadas_e_role(self):
        med = {"W": 100, "H_foto": 100, "itens": [
            {"tag":"div", "role":"button", "texto":"Abrir", "x":-10, "y":10, "w":30, "h":20, "sombra":"0 2px 4px black"},
            {"tag":"input", "tipo":"password", "texto":"Chave", "x":80, "y":90, "w":40, "h":30},
            {"tag":"button", "x":-40, "y":0, "w":20, "h":10}
        ]}
        a, b = imp.elementos_medidos(med)
        self.assertEqual("botao", a["tipo"])
        self.assertEqual([0.0, .1, .2, .2], a["caixa"])
        self.assertEqual("0 2px 4px black", a["estilo_site"]["sombra"])
        self.assertEqual([.8, .9, .2, .1], b["caixa"])
        from interface_modern import tipo_input
        self.assertEqual("password", tipo_input(b))

    def test_uri_escapa_espacos_e_caracteres(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "página #1.html"
            uri = imp._uri(str(caminho))
            self.assertIn("%20", uri)
            self.assertIn("%23", uri)
            self.assertNotIn("#", uri)
