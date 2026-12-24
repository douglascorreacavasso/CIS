"""Pure native renderer invariants; no browser or arbitrary data."""
import pathlib,sys,unittest
from html.parser import HTMLParser
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))
from campos_dom import metadados,render_campo
class Parser(HTMLParser):
    def __init__(self,html):super().__init__();self.tags=[];self.data=[];self.feed(html)
    def handle_starttag(self,t,a):self.tags.append((t,dict(a)))
    def handle_data(self,d):self.data.append(d)
class GuardTests(unittest.TestCase):
    def test_option_bounds_escape_no_source_values(self):
        options=[{"rotulo":'<script>alert(1)</script>' if i==0 else f"Opção {i}","value":"SECRET","selected":True,"desativado":i==1} for i in range(100)]
        src={"tag":"select","rotulo_campo":'A" onclick="alert(1)',"obrigatorio":True,"opcoes_campo":options}
        meta=metadados(src);self.assertEqual(len(meta["opcoes"]),40)
        h=render_campo({"do_site":True,"tipo":"campo","texto":"x","campo_dom":meta},"campo-css",'x:" onclick="alert(1)',"text")
        p=Parser(h);self.assertEqual(p.tags[0][0],"select");self.assertIn("required",p.tags[0][1])
        self.assertNotIn("onclick",p.tags[0][1]);self.assertNotIn("SECRET",h)
        self.assertIn("<script>alert(1)</script>",p.data);self.assertNotIn("script",[t for t,_ in p.tags])
        opts=[a for t,a in p.tags if t=="option"];self.assertEqual(len(opts),41)
        self.assertEqual([a for a in opts if "selected" in a],[opts[0]])
        self.assertEqual(opts[0]["value"],"");self.assertIn("disabled",opts[2])
    def test_multiple_no_selection(self):
        h=render_campo({"do_site":True,"texto":"Escolher","campo_dom":{"tag":"select","multiplo":True,"opcoes":[{"rotulo":"A","selected":True,"value":"x"}]}},"campo-css","","text")
        p=Parser(h);self.assertIn("multiple",p.tags[0][1]);self.assertFalse(any("selected" in a for _,a in p.tags))
    def test_legacy_native_without_inventing_options(self):
        p=Parser(render_campo({"do_site":True,"campo_tipo":"select","texto":"Escolher"},"campo-css","","text"))
        self.assertEqual(p.tags[0][0],"select");self.assertEqual(len([t for t,_ in p.tags if t=="option"]),1)
    def test_invalid_metadata_types_ignored(self):
        m=metadados({"tag":"textarea","obrigatorio":"true","somente_leitura":1,"rotulo_campo":{"html":"unsafe"},"opcoes_campo":{"bad":"x"}})
        self.assertFalse(m["obrigatorio"]);self.assertFalse(m["somente_leitura"]);self.assertEqual(m["rotulo"],"");self.assertEqual(m["opcoes"],[])
    def test_readonly_textarea_no_value(self):
        h=render_campo({"do_site":True,"texto":"Campo","campo_dom":{"tag":"textarea","somente_leitura":True,"value":"secret","placeholder":"Escreva"}},"campo-sobre","","text",fiel=True)
        p=Parser(h);self.assertEqual(p.tags[0][0],"textarea");self.assertIn("readonly",p.tags[0][1]);self.assertEqual(p.data,[]);self.assertNotIn("secret",h)
if __name__=="__main__":unittest.main()
