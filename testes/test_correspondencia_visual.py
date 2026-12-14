import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from correspondencia_visual import localizar, parear_imagem


class CorrespondenciaVisual(unittest.TestCase):
    def test_localiza_deslocamento_e_recusa_repeticao(self):
        ref=np.zeros((100,180),np.uint8)
        t=np.random.default_rng(8).integers(0,256,(24,30),dtype=np.uint8)
        ref[40:64,60:90]=t
        alvo=np.zeros_like(ref)
        alvo[43:67,68:98]=t
        r=localizar(ref,alvo,[60,40,30,24])
        self.assertEqual("localizado",r["estado"])
        self.assertEqual(68,r["caixa"]["x"])
        alvo[10:34,34:64]=t
        self.assertEqual("pico_ambiguo",localizar(ref,alvo,[60,40,30,24])["estado"])
        self.assertEqual("textura_insuficiente",localizar(ref,alvo,[0,0,20,20])["estado"])

    def test_associa_controle_sem_inventar_css(self):
        ref=np.zeros((100,200),np.uint8)
        t=np.random.default_rng(4).integers(0,256,(20,40),dtype=np.uint8)
        ref[30:50,60:100]=t
        alvo=np.zeros_like(ref);alvo[30:50,65:105]=t
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.png";b=Path(tmp)/"b.png"
            Image.fromarray(ref).save(a);Image.fromarray(alvo).save(b)
            e={"id":"ref","tipo":"botao","caixa":[.3,.3,.2,.2]}
            c={"id":"s1","papel":"botao","caixa":{"x":65,"y":30,"width":40,"height":20}}
            r=parear_imagem(a,b,[e],[c])
            self.assertEqual("s1",r["controles"][0]["id"])
            self.assertEqual({},r["controles"][0]["css_original"])
            self.assertEqual([],parear_imagem(a,b,[e,e],[c])["controles"])
