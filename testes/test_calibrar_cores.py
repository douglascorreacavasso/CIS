import unittest
from calibrar_cores import propostas, valor_seguro


class CalibrarCores(unittest.TestCase):
    def test_grupos_e_combinacao(self):
        a={"background-color":"rgb(10, 20, 30)","color":"rgb(255, 255, 255)","opacity":"1"}
        b={"background-color":"rgb(30, 20, 10)","color":"rgb(0, 0, 0)","opacity":"1"}
        p=propostas(a,b)
        self.assertEqual(["fundo","texto","combinado"],[q["nome"] for q in p])
        self.assertEqual(2,len(p[-1]["css"]))
        self.assertEqual([],propostas(a,a))

    def test_somente_css_permitido(self):
        for prop,v in (("background-image","url(https://example.com/x)"),
                       ("color","rgb(0,0,0);position:fixed"),("opacity","2"),
                       ("width","100px"),("box-shadow","var(--x)")):
            self.assertIsNone(valor_seguro(prop,v))
        self.assertEqual("linear-gradient(90deg, red, blue)",
                         valor_seguro("background-image","linear-gradient(90deg, red, blue)"))
        self.assertEqual("none",valor_seguro("box-shadow","none"))
