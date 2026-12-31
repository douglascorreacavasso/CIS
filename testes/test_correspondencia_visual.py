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

    def test_cor_distingue_controles_de_mesma_luminancia(self):
        # Equal grayscale texture in two different chromas, no external assets.
        rng=np.random.default_rng(14)
        v=rng.integers(70,240,(24,32),dtype=np.uint8)
        red=np.stack([v,np.zeros_like(v),np.zeros_like(v),np.full_like(v,255)],axis=2)
        green=np.stack([np.zeros_like(v),np.rint(v.astype(float)*.299/.587).astype(np.uint8),np.zeros_like(v),np.full_like(v,255)],axis=2)
        ref=np.zeros((100,180,4),np.uint8);ref[...,3]=255;ref[39:63,65:97]=red
        target=ref.copy();target[39:63,65:97]=green;target[63:87,70:102]=red
        gray=lambda a:np.asarray(Image.fromarray(a).convert('L'))
        self.assertEqual(localizar(gray(ref),gray(target),[65,39,32,24])["estado"],"pico_ambiguo")
        f=localizar(gray(ref),gray(target),[65,39,32,24],ref_rgba=ref,alvo_rgba=target)
        self.assertEqual(f["estado"],"localizado")
        self.assertEqual(f["caixa"]["y"],63)
        self.assertEqual(f["cor"]["p90_ab"],0.)
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"ref.png"; b=Path(tmp)/"alvo.png"
            Image.fromarray(ref).save(a); Image.fromarray(target).save(b)
            element={"id":"ref","tipo":"botao","caixa":[65/180,39/100,32/180,24/100]}
            control1={"id":"verde","papel":"botao","caixa":{"x":65,"y":39,"width":32,"height":24}}
            control2={"id":"vermelho","papel":"botao","caixa":{"x":70,"y":63,"width":32,"height":24}}
            result=parear_imagem(a,b,[element],[control1,control2])
            self.assertEqual([c["id"] for c in result["controles"]],["vermelho"])
            self.assertEqual(result["controles"][0]["evidencia_cromatica"]["p90_ab"],0)
            self.assertEqual(result["controles"][0]["css_original"],{})
        target[63:87,70:102]=green
        self.assertEqual(localizar(gray(ref),gray(target),[65,39,32,24],ref_rgba=ref,alvo_rgba=target)["estado"],"cor_ou_transparencia_incompativel")

    def test_transparencia_e_parametros_invalidos(self):
        ref=np.random.default_rng(12).integers(0,256,(80,80),dtype=np.uint8)
        rgba=np.stack([ref,ref,ref,np.full_like(ref,255)],axis=-1)
        rgba[20:40,20:40,3]=0
        self.assertEqual(localizar(ref,ref,[20,20,20,20],ref_rgba=rgba,alvo_rgba=rgba)["estado"],"transparencia_indeterminada")
        self.assertEqual(localizar(ref,ref,[20,20,20,20],raio=float('nan'))["estado"],"raio_invalido")
        self.assertEqual(localizar(ref.astype(float),ref,[20,20,20,20])["estado"],"escalas_incompativeis")
