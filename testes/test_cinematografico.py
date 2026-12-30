"""Cinematic mode: aesthetic transformation, same size and exact protection."""
import unittest
import numpy as np
from qualidade_foto import melhorar
from cinematografico import linearizar,codificar,cinema
class Cinema(unittest.TestCase):
    def test_guardrails(self):
        a=np.zeros((180,320,3),np.uint8);a[...,:]=[10,12,8];a[75:100,65:250]=[250,180,80]
        p=np.zeros(a.shape[:2],np.uint8);p[60:120,100:140]=255
        b,meta=melhorar(a,1,p,"cinema_float32",intensidade=1)
        self.assertEqual(b.shape,a.shape)
        self.assertTrue(np.array_equal(a[p>0],b[p>0]))
        self.assertGreater(meta["pixels_cinema"],0)
        self.assertFalse(meta["detalhe_optico_recuperado"])
        self.assertTrue(meta["transformacao_estetica"])
        self.assertTrue(np.array_equal(cinema(a,0),a))
        with self.assertRaises(ValueError):melhorar(a,2,p,"cinema_float32",1)
        with self.assertRaises(ValueError):cinema(a,1.1)
    def test_srgb_roundtrip(self):
        a=np.arange(256,dtype=np.float32)/255
        self.assertLess(float(np.max(np.abs(a-codificar(linearizar(a))))),1e-6)
if __name__=="__main__":unittest.main()
