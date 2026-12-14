import tempfile
from pathlib import Path
import unittest
from PIL import Image
from comparar_capturas import comparar


class CompararCapturas(unittest.TestCase):
    def test_medidas_e_dimensoes(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.png";b=Path(tmp)/"b.png"
            im=Image.new("RGB",(2,2),(0,0,0));im.save(a);im.save(b)
            self.assertEqual(0,comparar(a,b)["mae_rgb_0_255"])
            im.putpixel((0,0),(100,100,100));im.save(b)
            r=comparar(a,b)
            self.assertEqual(25,r["mae_rgb_0_255"])
            self.assertEqual(25,r["pixels_desvio_maior_que_20_pct"])
            Image.new("RGB",(3,2)).save(b)
            with self.assertRaises(ValueError):
                comparar(a,b)
