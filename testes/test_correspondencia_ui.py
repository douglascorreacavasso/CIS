import unittest
from correspondencia_ui import parear


def e(texto,id=None,x=100,papel="botao"):
    return dict(texto=texto,id=id,papel=papel,caixa=dict(x=x,y=50,width=100,height=40))


class CorrespondenciaUI(unittest.TestCase):
    def test_rotulo_unico_e_geometria(self):
        r=parear([e(" Salvar  alterações ")],[e("SALVAR alterações","s1",104)])
        self.assertEqual("s1",r["controles"][0]["id"])
        self.assertEqual("#s1 button",r["controles"][0]["seletor"])

    def test_recusa_ambiguidade_distancia_e_papel(self):
        r=parear([e("Salvar"),e("Salvar"),e("Fechar"),e("Nome",papel="campo")],
                 [e("Salvar","s1"),e("Fechar","s2",400),e("Nome","s3")])
        self.assertEqual([],r["controles"])
        self.assertEqual(["rotulo_ambiguo","rotulo_ambiguo","geometria_insuficiente","sem_correspondente"],
                         [x["motivo"] for x in r["recusados"]])

    def test_limite_e_id_repetido(self):
        a=[e(str(i)) for i in range(8)]
        b=[e(str(i),"s"+str(i)) for i in range(8)]
        r=parear(a,b)
        self.assertEqual(6,len(r["controles"]))
        self.assertEqual(2,r["excedentes"])
        self.assertEqual([],parear([e("A")],[e("A","s1"),e("B","s1")])["controles"])
