import unittest
from layout import plano_celular


class LayoutResponsivo(unittest.TestCase):
    def test_escala_maxima_nas_bordas(self):
        for x in (0,90):
            corpo='<div class="el botao" style="left:%s%%;top:20%%;width:10%%;height:5%%"></div>' % x
            novo, fatias, css, regioes=plano_celular(corpo,1000,700,escala_max=1.6)
            self.assertEqual(1,len(regioes))
            self.assertLessEqual(regioes[0]["escala_celular"],1.6)
            self.assertIn("--ms:",novo)
            self.assertIn("assets/fundo.jpg",css)

    def test_captura_vertical_nao_recortada(self):
        corpo='<div class="el botao" style="left:0%;top:20%;width:10%;height:5%"></div>'
        self.assertEqual((corpo,"","",[]),plano_celular(corpo,390,844))
