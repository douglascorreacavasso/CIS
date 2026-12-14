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


    def test_geometria_posicao_tamanho_e_iou(self):
        from comparar_capturas import geometria
        a=dict(x=10,y=20,width=100,height=50)
        self.assertEqual(1,geometria(a,a)["iou"])
        b=dict(x=30,y=20,width=80,height=50)
        r=geometria(a,b)
        self.assertEqual([20,0],r["deslocamento_xy_px"])
        self.assertEqual([-20,0],r["variacao_wh_px"])
        self.assertEqual(.8,r["iou"])
        self.assertEqual("sem_medicao_valida",geometria(a,None)["estado"])

    def test_candidato_nao_esconde_regressao_local(self):
        from comparar_capturas import avaliar_candidato
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.png";b=Path(tmp)/"b.png";c=Path(tmp)/"c.png"
            ref=Image.new("RGB",(80,80));ref.save(a)
            anterior=Image.new("RGB",(80,80),(30,30,30))
            anterior.paste((0,0,0),(0,0,10,10));anterior.save(b)
            candidato=ref.copy()
            candidato.paste((90,90,90),(0,0,10,10));candidato.save(c)
            r=avaliar_candidato(a,b,c)
            self.assertGreater(r["ganho_mae"],0)
            self.assertFalse(r["candidato_visual"])
            self.assertEqual([0,0,10,10],r["regioes_regredidas"][0]["caixa_px"])
            ref.save(c)
            r=avaliar_candidato(a,b,c)
            self.assertTrue(r["candidato_visual"])
            self.assertFalse(r["homologado"])
