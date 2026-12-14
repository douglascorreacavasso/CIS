import unittest
from menus_dom import destino, itens, configuracao
from menus_runtime import html_runtime


class MenusDOM(unittest.TestCase):
    def test_destinos(self):
        self.assertEqual("https://example.com/a",destino("https://example.com/a"))
        for v in ("javascript:alert(1)","data:text/html,x","//example.com","pagina.html","#secao","https://u:p@example.com","https://x.com/a\n"):
            self.assertIsNone(destino(v))

    def test_preserva_rotulos_sem_inventar_link(self):
        e=dict(id="s1",tipo="botao",do_site=True,menu_site=[
            dict(texto="Opção",href="https://example.com"),dict(texto="Local",href="local.html"),
            dict(texto="Bloqueado",href="https://example.com",desativado=True)])
        m=configuracao([e])
        self.assertEqual(3,len(m["s1"]))
        self.assertIsNone(m["s1"][1]["href"])
        self.assertTrue(m["s1"][2]["desativado"])
        self.assertEqual({},configuracao([dict(e,acao="topo")]))
        self.assertEqual({},configuracao([dict(e,desativado_site=True)]))
        self.assertNotIn("</script><img",html_runtime({"x":[dict(texto="</script><img>")]},[]))


    def test_submenus_limitados_e_destinos(self):
        m=itens([{"texto":"Produtos","filhos":[{"texto":"Detalhe","href":"https://example.com/p"},{"texto":"Inválido","href":"javascript:alert(1)"}]}])
        self.assertEqual("https://example.com/p",m[0]["filhos"][0]["href"])
        self.assertIsNone(m[0]["filhos"][1]["href"])
        q={"texto":"Raiz"}
        q["filhos"]=[q]
        x=itens([q])
        for _ in range(3):
            x=x[0]["filhos"]
        self.assertNotIn("filhos",x[0])
        muitos=itens([{"texto":str(i),"filhos":[{"texto":str(j)} for j in range(40)]} for i in range(40)])
        self.assertLessEqual(sum(1+len(q.get("filhos",[])) for q in muitos),80)
