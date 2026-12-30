"""Retification: geometry is opt-in; genuine curves and protected areas are preserved."""
import unittest
import cv2
import numpy as np
from qualidade_foto import melhorar
from geometria_evidenciada import corrigir
class Geometry(unittest.TestCase):
    def test_orthogonal_warp(self):
        a=np.full((512,704,3),25,np.uint8)
        cv2.rectangle(a,(65,50),(290,195),(160,190,220),-1)
        cv2.rectangle(a,(390,45),(635,185),(230,170,50),6,cv2.LINE_AA)
        cv2.line(a,(55,310),(305,420),(80,210,240),4,cv2.LINE_AA)
        cv2.circle(a,(525,370),71,(200,190,90),6,cv2.LINE_AA)
        cv2.circle(a,(525,370),31,(130,200,240),-1,cv2.LINE_AA)
        cv2.line(a,(55,270),(305,270),(230,220,150),3,cv2.LINE_AA)
        y,x=np.mgrid[:512,:704].astype(np.float32);mx=x.copy();mx[:,40:310]+=np.sin(y[:,40:310]/12)*1.30;my=y.copy();my[42:204,45:310]+=np.sin(x[42:204,45:310]/17)*1.0
        blur=cv2.GaussianBlur(cv2.remap(a,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101),(0,0),2.2)
        _,enc=cv2.imencode('.jpg',cv2.cvtColor(blur,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,72]);b=cv2.imdecode(enc,1)
        o,info=melhorar(b,1,None,"geometria_evidenciada",1)
        self.assertGreater(info["linhas_aceitas"],0)
        self.assertGreater(cv2.PSNR(cv2.cvtColor(a,cv2.COLOR_RGB2BGR),o),cv2.PSNR(cv2.cvtColor(a,cv2.COLOR_RGB2BGR),b)+.3)
        self.assertTrue(np.array_equal(o[275:465,430:620],b[275:465,430:620]))
        self.assertTrue(np.array_equal(melhorar(b,1,None,"geometria_evidenciada",0)[0],b))
        mask=np.zeros(b.shape[:2],np.uint8);mask[:,60:80]=255
        self.assertTrue(np.array_equal(melhorar(b,1,mask,"geometria_evidenciada",1)[0][mask>0],b[mask>0]))
        with self.assertRaises(ValueError):melhorar(b,2,None,"geometria_evidenciada")
if __name__=="__main__":unittest.main()
