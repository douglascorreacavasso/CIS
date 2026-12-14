import unittest
from hierarquia_ui import estrutura


def el(id, tipo, caixa, **kw):
    return dict(id=id, tipo=tipo, caixa=caixa, **kw)


class HierarquiaUI(unittest.TestCase):
    def test_pai_menor_formulario_e_sugestoes(self):
        e = [el("p","painel",[0,0,1,1]),
             el("f","painel",[.1,.1,.6,.8], do_site=True, texto="formulário"),
             el("a","campo",[.2,.2,.4,.08], texto="E-mail"),
             el("b","campo",[.2,.4,.4,.08], texto="Senha"),
             el("c","botao",[.2,.6,.25,.08], texto="Enviar"),
             el("d","botao",[.8,.8,.1,.1], manual=True)]
        r = estrutura(e)
        n = {x["id"]:x for x in r["nos"]}
        self.assertEqual("p", n["f"]["pai"])
        self.assertEqual("f", n["a"]["pai"])
        self.assertEqual("campo:email", n["a"]["papel"])
        self.assertEqual("foco_visivel", n["a"]["efeito_sugerido"])
        self.assertNotIn("efeito_sugerido", n["d"])
        self.assertEqual([{"container":"f","campos":["a","b"],"acoes":["c"],"origem":"dom"}], r["formularios"])
        self.assertNotIn("pai", e[2])

    def test_sobreposicao_nao_e_pai_e_caixas_invalidas(self):
        r = estrutura([el("a","painel",[0,0,.5,.5]), el("b","painel",[0,0,.5,.5]),
                       el("c","botao",[.4,.4,.2,.2]), el("d","texto",[0,0,-1,1]),
                       el("e","texto",[0,0,float("nan"),1]), el("f","texto",[0,0,.1,.1],ignorar=True)])
        self.assertEqual(3, len(r["nos"]))
        self.assertTrue(all(n["pai"] is None for n in r["nos"]))

    def test_pagina_vazia_e_caixa_recortada(self):
        self.assertEqual([], estrutura([])["nos"])
        r = estrutura([el("a","campo",[-.1,.2,.3,.1])])
        self.assertEqual([0,.2,.2,.1], r["nos"][0]["caixa"])


    def test_formulario_sem_borda_exige_acao_proxima(self):
        e=[el("a","campo",[.2,.2,.4,.06],texto="Nome"),
           el("b","campo",[.2,.28,.4,.06],texto="E-mail"),
           el("c","botao",[.2,.37,.2,.06],texto="Enviar")]
        r=estrutura(e)
        self.assertEqual(1,len(r["formularios"]))
        self.assertEqual("alinhamento_sem_borda",r["formularios"][0]["origem"])
        self.assertEqual(["a","b"],r["formularios"][0]["campos"])
        self.assertTrue(all(n["pai"] is None for n in r["nos"]))
        self.assertEqual([],estrutura(e[:2])["formularios"])
        e[2]["caixa"][1]=.8
        self.assertEqual([],estrutura(e)["formularios"])

    def test_colunas_independentes(self):
        e=[el("a","campo",[.1,.1,.3,.05]),el("b","campo",[.6,.18,.3,.05]),
           el("c","botao",[.1,.26,.2,.05])]
        self.assertEqual([],estrutura(e)["formularios"])
