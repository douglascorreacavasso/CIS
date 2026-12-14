import unittest
from estilos_dom import seguro, estilo


class EstilosDOM(unittest.TestCase):
    def test_gradiente_vidro_e_borda(self):
        e={"do_site":True,"estilo_site":{"fundo":"rgba(12, 20, 40, 0.5)",
            "imagem_fundo":"linear-gradient(120deg, rgb(10, 20, 40), rgb(80, 90, 100))",
            "cor":"rgb(255, 255, 255)","raio":"12px","borda_largura":"2px",
            "borda_cor":"rgb(100, 120, 140)","borda_estilo":"solid","sombra":"rgba(0, 0, 0, 0.4) 0px 4px 10px",
            "filtro_fundo":"blur(8px)","opacidade":"0.8"}}
        css=estilo(e,1000)
        for x in ("background-image:linear-gradient(","backdrop-filter:blur(0.8000cqw)",
                  "border-radius:1.2000cqw","opacity:0.8000","box-shadow:","border-style:solid"):
            self.assertIn(x,css)
        self.assertEqual("",estilo(dict(e,do_site=False),1000))
        self.assertEqual("",estilo(dict(e,estilo_dom_desativado=True),1000))

    def test_rejeita_valores_externos_e_injecao(self):
        for v in ('url(https://example.com/a.png)','rgb(0,0,0);position:fixed',
                  'expression(alert(1))','rgb(0,0,0)" onmouseover="x','var(--x)','/*x*/red'):
            self.assertIsNone(seguro(v))
        self.assertNotIn("background-image",estilo({"do_site":True,
            "estilo_site":{"imagem_fundo":"url(https://example.com)" }},1000))


    def test_tipografia_medida_e_preservacao(self):
        e={"tipo":"botao","do_site":True,"estilo_site":{"fonte":"Arial","tam":18,
            "peso_fonte":"400","estilo_fonte":"italic","espacamento_letra":"1px",
            "altura_linha":"24px","alinhamento":"center","transformacao_texto":"none"}}
        css=estilo(e,1440)
        for q in ("font-family:Arial,sans-serif","font-size:1.2500cqw","--cis-peso:400",
                  "letter-spacing:0.0694cqw","line-height:1.6667cqw","font-style:italic"):
            self.assertIn(q,css)
        self.assertEqual("",estilo(dict(e,efeito_aprendido={"receita_css":"x"}),1440))
        e["estilo_site"]["fonte"]="Arial;position:fixed"
        self.assertNotIn("font-family",estilo(e,1440))


    def test_espacamento_interno_e_alinhamento(self):
        e={"tipo":"botao","do_site":True,"estilo_site":{"padding":"4px 20px 8px 12px",
            "display":"flex","espaco_flex":"6px","alinhamento_flex":"flex-start",
            "alinhamento_vertical":"center","quebra_texto":"normal","tam":16}}
        css=estilo(e,1000)
        for q in ("padding:0.4000cqw 2.0000cqw 0.8000cqw 1.2000cqw",
                  "gap:0.6000cqw","justify-content:flex-start","align-items:center",
                  "--cis-quebra:normal","--cis-flex-rotulo:0 1 auto","--cis-tipografia-medida:1"):
            self.assertIn(q,css)
        e["estilo_site"]["padding"]="1px;position:fixed"
        self.assertNotIn("padding:",estilo(e,1000))
        e["estilo_site"].update(display="inline-block",alinhamento="right")
        self.assertIn("justify-content:flex-end",estilo(e,1000))
