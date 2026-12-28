import unittest,sys,pathlib
import numpy as np,cv2
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import restauro_r22 as R
class TestR22(unittest.TestCase):
 def setUp(self):
  cv2.setNumThreads(1);y,x=np.indices((128,160))
  self.truth=np.clip(np.rint(np.stack([65+.004*(x-70)**2+.006*(y-55)**2,90+.006*(x-80)**2+.004*(y-64)**2,125+.004*(x-60)**2+.002*(y-40)**2],-1)),0,255).astype(np.uint8)
  self.mask=np.zeros((128,160),np.uint8);self.mask[52:72,55:82]=255;self.mask[77:82,65:78]=255;self.damaged=self.truth.copy();self.damaged[self.mask>0]=[240,245,250]
 def test_exact_outside_and_methods(self):
  for method in R.METHODS:
   with self.subTest(method=method):
    before=self.damaged.copy();out,diag,m=R.restore(before,self.mask,method)
    self.assertTrue(np.array_equal(before,self.damaged));self.assertTrue(np.array_equal(out[~m],before[~m]));self.assertEqual(diag['outside_mae'],0);self.assertTrue(diag['estimate_only'])
 def test_quadratic_improves_curved_fixture(self):
  mask=self.mask>0;result,_,_=R.restore(self.damaged,self.mask,'r22_quadratico')
  a=cv2.inpaint(self.damaged,self.mask,4,cv2.INPAINT_TELEA);b=cv2.inpaint(self.damaged,self.mask,4,cv2.INPAINT_NS)
  error=lambda im:np.abs(im.astype(float)-self.truth)[mask].mean()
  self.assertLess(error(result),min(error(a),error(b)))
 def test_rejects_and_protects(self):
  for method in R.METHODS:
   for invalid in [np.zeros_like(self.mask),np.ones_like(self.mask)*255,np.zeros((2,2),np.uint8)]:
    with self.assertRaises(ValueError):R.restore(self.damaged,invalid,method)
   protect=np.zeros_like(self.mask);protect[53:55,60:63]=255;dam=self.damaged.copy();dam[protect>0]=self.truth[protect>0];out,_,_=R.restore(dam,self.mask,method,protect)
   self.assertTrue(np.array_equal(out[protect>0],dam[protect>0]))
if __name__=='__main__':unittest.main()

