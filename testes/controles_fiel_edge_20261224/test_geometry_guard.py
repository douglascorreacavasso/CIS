import unittest
from campos_dom import geometria_fiel_dom,render_campo
class Guard(unittest.TestCase):
 def test_no_dom_no_change(self):
  for e in ({'tipo':'campo','texto':'Nome'}, {'do_site':True,'campo_tipo':'select'}, {'do_site':False,'campo_dom':{'tag':'input'}}):
   self.assertEqual(geometria_fiel_dom(e,[10,10,100,20],[0,0,120,40]),"")
 def test_exact_relative_bbox(self):
  e={'do_site':True,'campo_dom':{'tag':'input'}}
  self.assertEqual(geometria_fiel_dom(e,[10,10,100,20],[0,0,120,40]),';left:8.3333%;top:25.0000%;width:83.3333%;height:50.0000%;right:auto;bottom:auto;box-sizing:border-box;padding:0 .45em')
 def test_invalid_geometry(self):
  e={'do_site':True,'campo_dom':{'tag':'textarea'}}
  for b in ([0,0,0,0],[0,0,float('nan'),1],[1000,1000,2,2],[0,0,10**1000,1],None):
   self.assertEqual(geometria_fiel_dom(e,b,[0,0,20,20]),"")
 def test_clip_at_sprite(self):
  v=geometria_fiel_dom({'do_site':True,'campo_dom':{'tag':'select'}},[-10,-10,20,20],[0,0,20,20])
  self.assertIn('left:0.0000%;top:0.0000%;width:50.0000%;height:50.0000%',v)
 def test_no_external_css_value(self):
  e={'do_site':True,'texto':'Nome','campo_dom':{'tag':'input','value':'PRIVATE','placeholder':'Nome'}}
  st=geometria_fiel_dom(e,[1,1,8,8],[0,0,10,10]);out=render_campo(e,'campo-sobre',st,'text',fiel=True)
  self.assertNotIn('PRIVATE',out);self.assertIn('box-sizing:border-box',out)
if __name__=='__main__':unittest.main()
