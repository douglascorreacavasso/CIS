import unittest
import numpy as np
from profundidade_ui import sombra, pistas


class ProfundidadeUI(unittest.TestCase):
    def test_sombra_gradual_e_fundo_plano(self):
        img = np.full((300,400,3),220,np.uint8)
        caixa=[.25,1/3,.5,1/3]
        img[100:200,100:300]=245
        self.assertIsNone(sombra(img,caixa))
        for i in range(36,0,-1):
            valor=220-int(35*(36-i)/36)
            img[100-i:200+i,100-i:300+i]=valor
        img[100:200,100:300]=245
        s=sombra(img,caixa)
        self.assertIsNotNone(s)
        self.assertEqual("pista_visual_2d",s["natureza"])
        self.assertGreaterEqual(len(s["lados"]),2)

    def test_sem_sombra_na_borda_e_dom(self):
        img=np.full((100,100,3),100,np.uint8)
        self.assertIsNone(sombra(img,[0,0,.5,.5]))
        e=[dict(id="a",tipo="painel",do_site=True,caixa=[.1,.1,.5,.5],estilo_site={"sombra":"0 2px 4px #222"}),
           dict(id="b",tipo="painel",ignorar=True,caixa=[.1,.1,.5,.5])]
        self.assertEqual("sombra_css",pistas(img,e)[0]["tipo"])
        self.assertEqual(1,len(pistas(img,e)))
