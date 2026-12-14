import unittest
from calibrar_geometria import propostas


class CalibrarGeometria(unittest.TestCase):
    def test_propostas_separadas_e_combinadas(self):
        a=dict(x=100,y=100,width=100,height=50)
        b=dict(x=104,y=98,width=94,height=53)
        p=propostas(a,b)
        self.assertEqual(["posicao","dimensoes","combinado"],[q["nome"] for q in p])
        self.assertEqual([-4,2,6,-3],p[-1]["delta_px"])
        self.assertEqual([],propostas(a,a))
        self.assertEqual([],propostas(a,dict(b,x=150)))
        self.assertEqual([],propostas(a,None))

    def test_nao_duplica_candidatos(self):
        a=dict(x=100,y=100,width=100,height=50)
        self.assertEqual(["posicao"],[q["nome"] for q in propostas(a,dict(a,x=103))])
        self.assertEqual([],propostas(a,dict(a,width=3)))
