import unittest
from calibrar_conjunto import planejar


class CalibrarConjunto(unittest.TestCase):
    def test_planos_independentes_e_conjuntos(self):
        a=dict(x=80,y=70,width=120,height=50)
        p=planejar([
            dict(original=a,atual=dict(a,x=92),css_original={"color":"rgb(255, 255, 255)"},
                 css_atual={"color":"rgb(0, 0, 0)"}),
            dict(original=a,atual=a,css_original={"opacity":"1"},css_atual={"opacity":"0.5"})
        ])
        self.assertEqual(["c1-geometria","c1-cores","c1-combinado","c2-cores","todos-combinados"],
                         [q["nome"] for q in p])
        self.assertEqual(2,len(p[-1]["ajustes"]))
        self.assertEqual([-12,0,0,0],p[-1]["ajustes"][0]["delta_px"])
        self.assertIsNone(p[-1]["ajustes"][1]["delta_px"])

    def test_limites_e_sem_alteracao(self):
        a=dict(x=0,y=0,width=100,height=50)
        self.assertEqual([],planejar([dict(original=a,atual=a)]))
        with self.assertRaises(ValueError):
            planejar([{}]*7)
