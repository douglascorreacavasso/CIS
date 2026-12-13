import unittest
import numpy as np
import cv2
import interface_modern as mod
from analisador import classificar_botoes
from revisar_analise import _parece_campo


class InterfaceModerna(unittest.TestCase):
    def fixture(self, fundo, botao, texto="Salvar", central=True, contorno=False):
        im = np.full((480, 640, 3), fundo, dtype=np.uint8)
        c = [200, 180, 180, 44]
        cv2.rectangle(im, (200, 180), (379, 223), (botao,)*3, 2 if contorno else -1)
        tx = 255 if central else 202
        cv2.putText(im, texto, (tx, 209), cv2.FONT_HERSHEY_SIMPLEX, .55,
                    (255 if botao < 128 else 0,)*3, 1, cv2.LINE_AA)
        el = dict(tipo="botao", caixa=c, texto=texto, texto_conf=93,
                  texto_caixa=[tx, 195, 70, 17], raio_borda=3)
        return im, el

    def test_botoes_sem_neon_claro_e_escuro(self):
        for fundo, botao in ((245, 65), (30, 200), (250, 205)):
            with self.subTest(fundo=fundo, botao=botao):
                im, el = self.fixture(fundo, botao)
                self.assertIsNotNone(mod.botao_plano(im, el))
                classificar_botoes(im, [el], 480, 640)
                self.assertEqual("botao", el["tipo"])
                self.assertEqual([200, 180, 180, 44], el["caixa"])
                self.assertTrue(el["evidencia_ui_plana"]["acao_hipotetica"])

    def test_nao_promove_texto_informativo_ou_contorno(self):
        for kw in ({"texto":"Estatística"}, {"central":False}, {"contorno":True}):
            im, el = self.fixture(245, 65, **kw)
            self.assertIsNone(mod.botao_plano(im, el))
        im, el = self.fixture(245, 65)
        el["texto_conf"] = 30
        self.assertIsNone(mod.botao_plano(im, el))

    def test_tipos_nativos_e_prefixos(self):
        for texto, esperado in (("E-mail","email"),("Senha","password"),("Telefone","tel"),
                                ("Pesquisar","search"),("URL","url"),("Nome","text"),
                                ("Email marketing","text"),("Mensagem","text")):
            self.assertEqual(esperado, mod.tipo_input({"texto":texto}))
        self.assertFalse(_parece_campo("nomeacao"))
        self.assertFalse(_parece_campo("database"))
        self.assertEqual("text", mod.tipo_input({"texto":"Nome","tipo_input":"script"}))
        self.assertEqual("tel", mod.tipo_input({"texto":"Nome","tipo_input":"tel"}))
