"""Regression: detail mode never resizes, respects protection and preserves flat areas."""
import unittest
import cv2
import numpy as np
from qualidade_foto import melhorar
from realce_detalhes import realcar
class RealceDetalhes(unittest.TestCase):
    def test_guardrails_and_known_blur(self):
        y,x=np.mgrid[:300,:900]
        g=(70+70*((x>100)&(x<780))+50*np.exp(-((y-.1*x-60)/3)**2)).astype(np.uint8)
        a=np.repeat(g[...,None],3,2);b=cv2.GaussianBlur(a,(0,0),1.5)
        mask=np.zeros(a.shape[:2],np.uint8);mask[:,320:400]=255
        c,info=melhorar(b,1,mask,"realce_detalhes")
        self.assertTrue(np.array_equal(c[:,320:400],b[:,320:400]))
        self.assertEqual(c.shape,b.shape)
        self.assertGreater(cv2.PSNR(a,c),cv2.PSNR(a,b))
        self.assertFalse(info["detalhe_optico_recuperado"])
        self.assertGreater(info["pixels_realce_detalhes"],0)
        with self.assertRaises(ValueError):melhorar(b,2,mask,"realce_detalhes")
    def test_identity_and_validation(self):
        img=np.full((12,12,3),70,np.uint8)
        self.assertTrue(np.array_equal(realcar(img),img))
        self.assertTrue(np.array_equal(realcar(img,0),img))
        for v in (-1,2,True,float("nan")):
            with self.assertRaises(ValueError):realcar(img,v)
if __name__=="__main__":unittest.main()
