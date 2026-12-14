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


    def test_grade_e_mapa_localizado(self):
        from comparar_capturas import salvar
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.png";b=Path(tmp)/"b.png";m=Path(tmp)/"mapa.png"
            im=Image.new("RGB",(17,13),(0,0,0));im.save(a)
            im.putpixel((16,12),(100,0,0))
            im.putpixel((0,0),(0,50,0));im.save(b)
            r=salvar(a,b,Path(tmp)/"r.json",mapa_saida=m)
            self.assertEqual([8,8],r["grade"])
            self.assertEqual(17*13,sum(q["caixa_px"][2]*q["caixa_px"][3] for q in r["regioes"]))
            self.assertEqual(2,sum(q["pixels_desvio_maior_que_20"] for q in r["regioes"]))
            self.assertGreater(r["mae_por_canal_rgb_0_255"][0],r["mae_por_canal_rgb_0_255"][1])
            with Image.open(m) as mapa:
                self.assertEqual((17,13),mapa.size)
                self.assertEqual((255,50,40),mapa.getpixel((16,12)))
                self.assertEqual((255,210,0),mapa.getpixel((0,0)))
                self.assertEqual((0,0,0),mapa.getpixel((1,1)))
