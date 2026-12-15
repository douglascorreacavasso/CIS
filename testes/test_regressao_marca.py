"""Regressões da API e do restaurador; rodar na raiz do CIS com unittest."""
import ast
import base64
import hashlib
import json
import threading
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def api_isolada(*nomes, **extra):
    """Carrega funções reais sem iniciar oficina, servidor ou modelos opcionais."""
    tree = ast.parse((ROOT / "marca_api.py").read_text(encoding="utf-8"))
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in nomes]
    assert len(nodes) == len(nomes)
    env = dict(os=os, re=re, tempfile=tempfile, cv2=cv2, np=np, hashlib=hashlib,
               json=json, threading=threading, _LIMITE_ENVIO=40 * 1024 * 1024)
    env.update(extra)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "marca_api.py", "exec"), env)
    return env


class TestPersistencia(unittest.TestCase):
    def setUp(self):
        self.env = api_isolada("_gravar_bytes", "_gravar_png", "_decodificar_envio", "_gravar_estado", "_estado")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name)

    def test_png_integridade_e_hash(self):
        im = np.arange(60, dtype=np.uint16).reshape(6, 10)
        path = self.p / "mapa.png"
        sha = self.env["_gravar_png"](path, im, novo=True)
        self.assertEqual(sha, hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertTrue(np.array_equal(cv2.imread(str(path), cv2.IMREAD_UNCHANGED), im))

    def test_original_nao_sobrescrito(self):
        path = self.p / "00.png"
        im = np.full((10, 12, 3), 200, np.uint8)
        self.env["_gravar_png"](path, im, novo=True)
        before = path.read_bytes()
        with self.assertRaises(FileExistsError):
            self.env["_gravar_png"](path, 255-im, novo=True)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(list(self.p.iterdir()), [path])

    def test_falha_publicacao_preserva_resultado(self):
        path = self.p / "00_limpa.png"
        path.write_bytes(b"resultado anterior")
        with patch.object(os, "replace", side_effect=OSError("falha simulada")):
            with self.assertRaises(OSError):
                self.env["_gravar_png"](path, np.zeros((4, 4, 3), np.uint8))
        self.assertEqual(path.read_bytes(), b"resultado anterior")
        self.assertEqual(list(self.p.iterdir()), [path])

    def test_falha_codificacao_preserva_resultado(self):
        path = self.p / "00_limpa.png"
        path.write_bytes(b"resultado anterior")
        with patch.object(cv2, "imencode", return_value=(False, None)):
            with self.assertRaises(OSError):
                self.env["_gravar_png"](path, np.ones((4, 4, 3), np.uint8))
        with self.assertRaises(ValueError):
            self.env["_gravar_png"](path, None)
        self.assertEqual(path.read_bytes(), b"resultado anterior")

    def test_json_atomico(self):
        self.env["_gravar_estado"](self.p, 0, {"nome": "prévia"})
        with patch.object(os, "replace", side_effect=OSError("falha simulada")):
            with self.assertRaises(OSError):
                self.env["_gravar_estado"](self.p, 0, {"nome": "novo"})
        self.assertEqual(self.env["_estado"](self.p, 0), {"nome": "prévia"})
        self.assertEqual(len(list(self.p.iterdir())), 1)

    def test_base64_valido_e_invalido(self):
        fn = self.env["_decodificar_envio"]
        self.assertEqual(fn("data:image/png;base64," + base64.b64encode(b"abc").decode()), b"abc")
        for invalid in ("", None, "a@b!", "abc"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                fn(invalid)

    def test_limite_base64_antes_e_depois(self):
        self.env["_LIMITE_ENVIO"] = 4
        fn = self.env["_decodificar_envio"]
        self.assertEqual(fn(base64.b64encode(b"abcd").decode()), b"abcd")
        for n in (5, 9):
            with self.subTest(n=n), self.assertRaises(ValueError):
                fn(base64.b64encode(b"a"*n).decode())

    def test_sem_motor_preserva_resultado(self):
        im = np.zeros((16,16,3), np.uint8)
        mask = np.zeros((16,16), np.uint8)
        mask[5:10, 5:10] = 255
        cv2.imwrite(str(self.p / "00_marca.png"), mask)
        cv2.imwrite(str(self.p / "00_pincel.png"), mask)
        target = self.p / "00_limpa.png"
        target.write_bytes(b"anterior")
        rs = SimpleNamespace(restaurar=lambda *a, **k: (im.copy(), {"escolhido": None}, {}))
        env = api_isolada("tratar", "_gravar_bytes", "_gravar_png", "_estado",
            _AQUECIDO=True, _pasta=lambda s: ("teste", str(self.p)),
            _foto=lambda p, idx: im.copy(), _mascara=lambda *a: np.zeros(mask.shape, np.uint8),
            lista=lambda p: [0], RS=rs, OF=SimpleNamespace(avisar_uso=lambda: None, iniciar=lambda: None))
        with self.assertRaisesRegex(ValueError, "resultado anterior preservado"):
            env["tratar"]("/marca/remover", {"idx": 0, "repetir": False})
        self.assertEqual(target.read_bytes(), b"anterior")
        self.assertFalse((self.p / "00_marca_total.png").exists())

    def test_tudo_protegido_preserva_resultado(self):
        im = np.zeros((16,16,3), np.uint8)
        mask = np.full((16,16), 255, np.uint8)
        cv2.imwrite(str(self.p / "00_marca.png"), mask)
        cv2.imwrite(str(self.p / "00_pincel.png"), mask)
        target = self.p / "00_limpa.png"
        target.write_bytes(b"anterior")
        env = api_isolada("tratar", _AQUECIDO=True,
            _pasta=lambda s: ("teste", str(self.p)), _foto=lambda *a: im.copy(),
            _mascara=lambda d,k,f: mask.copy() if k=="proteger" else np.zeros(f,np.uint8),
            OF=SimpleNamespace(avisar_uso=lambda: None, iniciar=lambda: None))
        with self.assertRaisesRegex(ValueError, "nenhuma região editável"):
            env["tratar"]("/marca/remover", {"idx": 0, "repetir": False})
        self.assertEqual(target.read_bytes(), b"anterior")


class TestImportacaoWeb(unittest.TestCase):
    def setUp(self):
        import time
        self.env = api_isolada("_destino_publico", "_baixar_imagem_publica", time=time)

    @staticmethod
    def dns(*ips):
        import socket
        return [(socket.AF_INET6 if ":" in ip else socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443)) for ip in ips]

    def test_destinos_locais_reservados_e_mistos(self):
        import socket
        for ip in ("127.0.0.1", "10.1.2.3", "169.254.169.254", "192.168.1.1", "::1", "::ffff:127.0.0.1", "224.0.0.1", "100.64.0.1", "0.0.0.0", "64:ff9b::7f00:1"):
            with self.subTest(ip=ip), patch.object(socket, "getaddrinfo", return_value=self.dns("8.8.8.8", ip)):
                with self.assertRaises(ValueError):
                    self.env["_destino_publico"]("https://example.com/x.png")

    def test_esquemas_credenciais_e_portas(self):
        import socket
        for url in ("file:///etc/passwd", "ftp://example.com/x", "https://a:b@example.com", "https://example.com:8080/x", "https://example.com/\nfoo"):
            with self.subTest(url=url), patch.object(socket, "getaddrinfo") as dns:
                with self.assertRaises(ValueError):
                    self.env["_destino_publico"](url)
                dns.assert_not_called()

    def test_download_publico_e_ip_fixado(self):
        import socket
        import http.client
        import io
        class Resposta(io.BytesIO):
            status = 200
            def getheader(self, k):
                return {"Content-Type": "image/png", "Content-Length": "3"}.get(k)
        conn = unittest.mock.MagicMock()
        conn.getresponse.return_value = Resposta(b"abc")
        with patch.object(socket, "getaddrinfo", return_value=self.dns("8.8.8.8")) as dns, patch.object(http.client, "HTTPSConnection", return_value=conn) as https, patch.object(socket, "create_connection") as criar:
            self.assertEqual(self.env["_baixar_imagem_publica"]("https://example.com/a%20b.png?q=1"), b"abc")
            conn._create_connection(("example.com", 443), 1)
            criar.assert_called_once_with(("8.8.8.8", 443), 1, None)
            https.assert_called_once()
            self.assertEqual(https.call_args.args[:2], ("example.com", 443))
            self.assertEqual(conn.request.call_args.args[:2], ("GET", "/a%20b.png?q=1"))
            self.assertEqual(dns.call_count, 1)

    def test_redirecionamento_para_rede_privada(self):
        import socket
        import http.client
        conn = unittest.mock.MagicMock()
        res = conn.getresponse.return_value
        res.status = 302
        res.getheader.return_value = "http://127.0.0.1/segredo"
        with patch.object(socket, "getaddrinfo", side_effect=[self.dns("8.8.8.8"), self.dns("127.0.0.1")]), patch.object(http.client, "HTTPSConnection", return_value=conn), patch.object(http.client, "HTTPConnection") as http:
            with self.assertRaises(ValueError):
                self.env["_baixar_imagem_publica"]("https://example.com/a")
            http.assert_not_called()
            conn.close.assert_called_once()

    def test_limite_e_tipo_de_resposta(self):
        import socket
        import http.client
        import io
        self.env["_LIMITE_ENVIO"] = 4
        class Resposta(io.BytesIO):
            status = 200
            def __init__(self, dados, cab):
                super().__init__(dados)
                self.cab = cab
            def getheader(self, k):
                return self.cab.get(k)
        for dados, cab in ((b"abcde", {}), (b"abc", {"Content-Length": "5"}), (b"abc", {"Content-Type": "text/html"}), (b"", {})):
            with self.subTest(cab=cab), patch.object(socket, "getaddrinfo", return_value=self.dns("8.8.8.8")), patch.object(http.client, "HTTPSConnection") as https:
                https.return_value.getresponse.return_value = Resposta(dados, cab)
                with self.assertRaises(ValueError):
                    self.env["_baixar_imagem_publica"]("https://example.com/x")
                https.return_value.close.assert_called_once()


class TestLimiteHTTP(unittest.TestCase):
    def test_corpo_excessivo_e_invalido_sem_leitura(self):
        tree = ast.parse((ROOT / "servidor.py").read_text(encoding="utf-8"))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Tratador")
        fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_do_post")
        from urllib.parse import urlparse
        env = {"urlparse": urlparse}
        exec(compile(ast.Module(body=[fn], type_ignores=[]), "servidor.py", "exec"), env)
        for headers, status in (({"Content-Length": str(57*1024*1024)}, 413), ({"Content-Length": "-1"}, 400), ({"Content-Length": "xx"}, 400), ({"Transfer-Encoding": "chunked"}, 400)):
            fake = SimpleNamespace(path="/api/marca/enviar", headers=headers, close_connection=False,
                                   _corpo=unittest.mock.MagicMock(), _json=lambda obj, code: code)
            self.assertEqual(env["_do_post"](fake), status)
            self.assertTrue(fake.close_connection)
            fake._corpo.assert_not_called()


class TestConcorrencia(unittest.TestCase):
    def test_operacao_concorrente_e_consulta(self):
        entrou, sair = threading.Event(), threading.Event()
        def tratar(rota, d):
            if rota.endswith("/remover"):
                entrou.set()
                if not sair.wait(5):
                    raise TimeoutError("teste")
            return {"ok": True}
        lock = threading.Lock()
        env = api_isolada("tratar_serializado", tratar=tratar, _OPERACAO_TRAVA=lock)
        fn = env["tratar_serializado"]
        resultado = []
        thread = threading.Thread(target=lambda: resultado.append(fn("/api/marca/remover", {})))
        thread.start()
        try:
            self.assertTrue(entrou.wait(2))
            with self.assertRaisesRegex(ValueError, "outra operação"):
                fn("/api/marca/retocar", {})
            self.assertEqual(fn("/api/marca/oficina", {}), {"ok": True})
            self.assertEqual(fn("/api/marca/aprendizado", {}), {"ok": True})
            with self.assertRaises(ValueError):
                fn("/api/marca/oficina", {"ligar": False})
        finally:
            sair.set()
            thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(resultado, [{"ok": True}])
        self.assertEqual(fn("/api/marca/enviar", {}), {"ok": True})

    def test_trava_liberada_em_excecao(self):
        lock = threading.Lock()
        def tratar(rota, d):
            raise OSError("falha")
        env = api_isolada("tratar_serializado", tratar=tratar, _OPERACAO_TRAVA=lock)
        with self.assertRaises(OSError):
            env["tratar_serializado"]("/api/marca/remover", {})
        self.assertFalse(lock.locked())


class TestConsensoMemoria(unittest.TestCase):
    def test_blocos_equivalentes_ao_algoritmo_anterior(self):
        import restaurador as rs
        rng = np.random.default_rng(125)
        for h, w, n in ((1, 11, 3), (19, 31, 4), (45, 21, 7)):
            cands = {str(k): (rng.integers(0, 256, (h,w,3), dtype=np.uint8),
                              rng.integers(0, 4, (h,w), dtype=np.uint8)) for k in range(n)}
            notas = {k: float(i)/2 for i,k in enumerate(cands)}
            pesos = {k: 0.1+0.1*i for i,k in enumerate(cands)}
            ks = list(cands)
            v = np.array([notas[k] for k in ks], np.float32)
            weights = np.exp((v-v.max())/2)
            weights *= np.array([pesos[k] for k in ks], np.float32)
            weights /= weights.sum()
            s = np.stack([cands[k][0].astype(np.float32) for k in ks])
            o = np.argsort(s, 0)
            ss = np.take_along_axis(s,o,0)
            i = (np.cumsum(weights[o],0)<0.5).sum(0,keepdims=True)
            expected = np.take_along_axis(ss,np.minimum(i,n-1),0)[0].astype(np.uint8)
            tipo = np.stack([cands[k][1] for k in ks]).max(0)
            for limite in (1, 300, 1_000_000):
                with self.subTest(h=h,w=w,n=n,limite=limite), patch.object(rs,"_CONSENSO_ELEMENTOS",limite):
                    out, t = rs.consenso(cands,notas,pesos)
                    self.assertTrue(np.array_equal(out,expected))
                    self.assertTrue(np.array_equal(t,tipo))

    def test_notas_e_pesos_invalidos(self):
        import restaurador as rs
        cands = {str(i): (np.zeros((2,2,3),np.uint8), np.zeros((2,2),np.uint8)) for i in range(3)}
        self.assertIsNone(rs.consenso(cands,{"0":1,"1":2,"2":float("inf")}))
        self.assertIsNone(rs.consenso(cands,{"0":1,"1":2,"2":3},{k:0 for k in cands}))
        self.assertIsNone(rs.consenso(cands,{"0":1,"1":2,"2":3},{"0":-1}))

class TestDimensoesImagem(unittest.TestCase):
    def test_png_gigante_bloqueado_antes_do_decoder(self):
        import struct
        import imagem_robusta as ir
        bruto = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 100000, 100000)
        with patch.object(ir, "_cv_com_avisos") as decoder:
            with self.assertRaisesRegex(ValueError, "megapixels"):
                ir.ler(bruto)
            decoder.assert_not_called()

    def test_jpeg_gigante_bloqueado_por_cabecalho(self):
        import imagem_robusta as ir
        from PIL import Image
        import io
        buf = io.BytesIO()
        Image.new("RGB", (20, 20)).save(buf, format="JPEG")
        b = buf.getvalue()
        with self.assertRaises(ValueError):
            ir.verificar_cabecalho(b, limite_pixels=399)
        self.assertEqual(ir.verificar_cabecalho(b, limite_pixels=400), (20, 20))

    def test_png_normal_preservado(self):
        import imagem_robusta as ir
        rng = np.random.default_rng(42)
        im = rng.integers(0, 256, (32, 44, 3), dtype=np.uint8)
        ok, buf = cv2.imencode(".png", im)
        self.assertTrue(ok)
        self.assertEqual(ir.verificar_cabecalho(buf.tobytes()), (44, 32))
        out, rel = ir.ler(buf.tobytes())
        self.assertTrue(np.array_equal(out, im))
        self.assertEqual(rel["tamanho"], [44, 32])

    def test_limite_pos_decode_antes_da_normalizacao(self):
        import imagem_robusta as ir
        with patch.object(ir, "verificar_cabecalho"), patch.object(ir, "_cv_com_avisos", return_value=(np.zeros((3,4,3),np.uint8), "")), patch.object(ir, "_validar_dimensoes", side_effect=ValueError("limite")), patch.object(ir, "_normalizar") as norm:
            with self.assertRaisesRegex(ValueError, "limite"):
                ir.ler(b"teste")
            norm.assert_not_called()

    def test_cabecalho_desconhecido_e_dimensoes_invalidas(self):
        import imagem_robusta as ir
        self.assertIsNone(ir.verificar_cabecalho(b"teste"))
        with self.assertRaises(ValueError):
            ir.verificar_cabecalho(b"teste", exigir=True)
        for w,h in ((0,10), (10,-1), (6001,6000)):
            with self.subTest(w=w,h=h), self.assertRaises(ValueError):
                ir._validar_dimensoes(w,h)

class TestMascaraSegura(unittest.TestCase):
    def setUp(self):
        self.fn = api_isolada("_mascara", "_decodificar_envio")["_mascara"]

    @staticmethod
    def b64(im):
        ok, buf = cv2.imencode(".png", im)
        assert ok
        return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode()

    def test_ausente_e_invalida_distintas(self):
        self.assertFalse(self.fn({}, "proteger", (4, 6)).any())
        for v in ("!inválido", base64.b64encode(b"texto").decode()):
            with self.subTest(v=v), self.assertRaisesRegex(ValueError, "máscara proteger inválida"):
                self.fn({"proteger": v}, "proteger", (4, 6))

    def test_alpha_e_vizinho_proximo(self):
        m = np.zeros((2, 3, 4), np.uint8)
        m[..., :3] = 255
        m[1, 2, 3] = 255
        out = self.fn({"proteger": self.b64(m)}, "proteger", (4, 6))
        esperado = np.zeros((4, 6), np.uint8)
        esperado[2:, 4:] = 255
        self.assertTrue(np.array_equal(out, esperado))

    def test_png_gigante_antes_do_decode(self):
        import struct
        b = b"\x89PNG\r\n\x1a\n" + struct.pack(">I",13) + b"IHDR" + struct.pack(">II",100000,100000)
        with patch.object(cv2, "imdecode") as dec:
            with self.assertRaises(ValueError):
                self.fn({"proteger": base64.b64encode(b).decode()}, "proteger", (4,6))
            dec.assert_not_called()

    def test_profundidade_16_bits(self):
        m = np.array([[0, 20*257, 21*257, 65535]], np.uint16)
        out = self.fn({"proteger": self.b64(m)}, "proteger", (1,4))
        self.assertEqual(out.tolist(), [[0,0,255,255]])


class TestNotasRestauracao(unittest.TestCase):
    def test_consenso_notas_negativas_explicitas(self):
        import restaurador as rs
        c = {str(i): (np.full((2,2,3), i*40, np.uint8), np.ones((2,2), np.uint8)) for i in range(3)}
        notas = {"0":-5., "1":-5., "2":-5.}
        self.assertIsNone(rs.consenso(c, notas))
        j,t = rs.consenso(c, notas, elegiveis=set(c))
        self.assertTrue(np.all(j == 40))
        self.assertTrue(np.all(t == 1))
        self.assertIsNone(rs.consenso(c, notas, elegiveis={"0","1"}))

    def test_nota_invalida_nao_supera_negativa_valida(self):
        import restaurador as rs
        im = np.full((24,32,3), 100, np.uint8)
        m = np.zeros((24,32),np.uint8)
        m[8:12,10:14] = 255
        fake = lambda *a: (im.copy(), np.ones_like(m))
        sel = SimpleNamespace(treinado=True, nota=lambda k,x: {"telea":-5., "ns":float("nan"), "camada":None}[k])
        with patch.object(rs,"FUNCS",{k:fake for k in ("telea","ns","camada")}), patch.object(rs,"seletor",return_value=sel), patch.object(rs,"receita_para",return_value=None), patch.object(rs,"rostos",return_value=[]), patch.object(rs,"contexto",return_value=np.zeros(7,np.float32)), patch.object(rs,"auditar",return_value=np.zeros(5,np.float32)), patch.object(rs,"situacao",return_value="teste"):
            _, rel, _ = rs.restaurar(im,m,motores=["telea","ns","camada"])
        self.assertEqual(rel["escolhido"],"telea")
        self.assertEqual(rel["diagnostico_motores"]["ns"],"sem nota válida")
        self.assertEqual(rel["diagnostico_motores"]["camada"],"sem nota válida")


class TestSeletorRobusto(unittest.TestCase):
    def test_amostras_invalidas_isoladas_preservam_previsao(self):
        import restaurador as rs
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);npz=p/"s.npz";exp=p/"e.jsonl"
            x=np.arange(12,dtype=np.float32)
            np.savez(npz,X_telea=np.stack([x,np.full(12,np.nan)]),y_telea=np.array([30.,10.]),
                     X_ns=np.zeros((2,12)),y_ns=np.array([15.]))
            exp.write_text("\n".join(json.dumps(e) for e in [
                None,{"medidas":[]},{"medidas":{"telea":[1,2]}},
                {"medidas":{"telea":["erro"]*12}},
                {"medidas":{"telea":x.tolist()},"escolhido":"telea"},
            ]),encoding="utf-8")
            antes=exp.read_bytes(),npz.read_bytes()
            with patch.object(rs,"ARQ_SINT",str(npz)),patch.object(rs,"ARQ_EXP",str(exp)):
                s=rs.Seletor()
                self.assertTrue(s.treinado)
                self.assertEqual(len(s.X["telea"]),2)
                self.assertGreaterEqual(s.amostras_invalidas,6)
                self.assertAlmostEqual(s.nota("telea",x),(30.+5*40.)/6.,places=4)
                self.assertIsNone(s.nota("ns",x))
                self.assertIsNone(s.nota("telea",np.full(12,np.nan)))
                self.assertIsNone(s.nota("telea",np.ones(11)))
                self.assertIsNone(s.nota("telea",x,viz=0))
                self.assertIsInstance(rs.pesos_pessoa(),dict)
            self.assertEqual((exp.read_bytes(),npz.read_bytes()),antes)

    def test_registro_resiste_a_linhas_invalidas_e_conta_sinteticos(self):
        import restaurador as rs
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);sint=p/"s.npz";exp=p/"e.jsonl"
            x=np.arange(12,dtype=np.float32)
            np.savez(sint,X_telea=x[None,:],y_telea=np.array([30.]))
            exp.write_text("null\n{invalido\n"+json.dumps({"medidas":{"telea":x.tolist()},"escolhido":"telea"})+"\n"+json.dumps({"medidas":{"telea":["erro"]},"escolhido":"telea"})+"\n",encoding="utf-8")
            antes=exp.read_bytes(),sint.read_bytes()
            with patch.object(rs,"APR",tmp),patch.object(rs,"ARQ_EXP",str(exp)),patch.object(rs,"ARQ_SINT",str(sint)),patch.object(rs,"ARQ_REGISTRO",str(p/"rel.md")),patch.object(rs,"_SEL",None),patch.object(rs,"regras",return_value={}):
                rel=rs.registro()
                self.assertEqual(rel["exemplos_sinteticos"],1)
                self.assertEqual(rel["registros_invalidos"],2)
                self.assertEqual(rel["experiencias"],2)
                self.assertEqual(rel["curva_acerto"],[1.0])
                self.assertTrue((p/"rel.md").is_file())
            self.assertEqual((exp.read_bytes(),sint.read_bytes()),antes)

    def test_avaliacao_temporal_inclui_rejeicoes_anteriores(self):
        import restaurador as rs
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);sint=p/"s.npz";exp=p/"e.jsonl"
            x=np.zeros(12)
            np.savez(sint,X_telea=x[None,:],y_telea=np.array([30.]),X_ns=x[None,:],y_ns=np.array([25.]))
            medidas={"telea":x.tolist(),"ns":x.tolist()}
            exp.write_text("\n".join(json.dumps(e) for e in [
                {"medidas":medidas,"escolhido":None,"recusados":["telea"]},
                {"medidas":medidas,"escolhido":"ns"},
                {"medidas":medidas,"escolhido":"telea"},
            ]),encoding="utf-8")
            with patch.object(rs,"ARQ_EXP",str(exp)),patch.object(rs,"ARQ_SINT",str(sint)):
                self.assertEqual(rs._acerto_do_seletor(),[1.0,0.5])

    def test_sem_nota_valida_nao_promove_candidato(self):
        import restaurador as rs
        im=np.full((24,32,3),100,np.uint8)
        m=np.zeros(im.shape[:2],np.uint8);m[8:12,10:14]=255
        sel=SimpleNamespace(treinado=True,nota=lambda *a:None)
        with patch.object(rs,"seletor",return_value=sel),patch.object(rs,"receita_para",return_value=None),patch.object(rs,"rostos",return_value=[]):
            out,rel,cands=rs.restaurar(im,m,motores=["telea","ns"])
        self.assertIsNone(rel["escolhido"])
        self.assertEqual(set(cands),{"telea","ns"})
        self.assertTrue(np.array_equal(out,im))

    def test_preferencia_rosto_nao_promove_candidato_sem_nota(self):
        import restaurador as rs
        im=np.full((24,32,3),100,np.uint8)
        m=np.zeros(im.shape[:2],np.uint8);m[8:12,10:14]=255
        sel=SimpleNamespace(treinado=True,nota=lambda k,x:15. if k=="telea" else None)
        with patch.object(rs,"seletor",return_value=sel),patch.object(rs,"receita_para",return_value=None),patch.object(rs,"rostos",return_value=[(0,0,32,24)]),patch.dict(rs.FUNCS,{"telea":lambda *a:(im.copy(),np.full_like(m,rs.INVENT)),"ns":lambda *a:(im.copy(),np.full_like(m,rs.ESTIM))}):
            _,rel,_=rs.restaurar(im,m,motores=["telea","ns"])
        self.assertEqual(rel["escolhido"],"telea")
        self.assertTrue(rel["revisar"])


class TestReferenciaAlternativa(unittest.TestCase):
    def setUp(self):
        import restaurador as rs
        self.rs = rs
        rng = np.random.default_rng(20261213)
        self.ref = rng.integers(30, 190, (80,120,3), dtype=np.uint8)
        self.mask = np.zeros((80,120), np.uint8)
        self.mask[32:42,52:60] = 255
        self.img = self.ref.copy()
        self.img[self.mask > 0] = 220

    def test_referencia_limpa_com_deslocamento_e_luz(self):
        o = cv2.warpAffine(self.ref, np.float32([[1,0,3],[0,1,-2]]), (120,80), borderMode=cv2.BORDER_REFLECT)
        o = (o.astype(np.int16)+10).astype(np.uint8)
        out, tipo = self.rs._varias_fotos(self.img, self.mask, {"outras":[o]})
        roi = self.mask > 0
        self.assertTrue(np.array_equal(out[roi],self.ref[roi]))
        self.assertTrue(np.all(tipo[roi]==self.rs.RECUP))

    def test_referencia_mesmo_defeito_com_luz(self):
        o = (self.img.astype(np.int16)+10).astype(np.uint8)
        self.assertIsNone(self.rs._varias_fotos(self.img,self.mask,{"outras":[o]}))

    def test_referencia_nao_correspondente(self):
        o = np.random.default_rng(45).integers(30,190,self.img.shape,dtype=np.uint8)
        self.assertIsNone(self.rs._varias_fotos(self.img,self.mask,{"outras":[o]}))

    def test_referencia_alinhamento_nao_finito(self):
        with patch.object(cv2,"matchTemplate",return_value=np.full((3,3),np.inf,np.float32)):
            self.assertIsNone(self.rs._varias_fotos(self.img,self.mask,{"outras":[self.ref]}))


class TestFluxoRealRestauracao(unittest.TestCase):
    """API real e motores CPU, sem treinar a oficina nem alterar acervo pessoal."""
    def setUp(self):
        import marca_api as api
        self.api = api
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for obj, attr, val in (
            (api, "BASE", str(self.root)),
            (api, "_AQUECIDO", True),
            (api.OF, "iniciar", lambda: None),
            (api.OF, "avisar_uso", lambda: None),
            (api.RS, "seletor", lambda: SimpleNamespace(treinado=False)),
            (api.RS, "receita_para", lambda *a, **k: None),
            (api.RS, "rostos", lambda *a, **k: []),
            (api.RS, "pesos_pessoa", lambda: {}),
            (api.RS, "lama_presente", lambda: False),
        ):
            p = patch.object(obj, attr, val)
            p.start()
            self.addCleanup(p.stop)

    @staticmethod
    def b64(im):
        ok, buf = cv2.imencode(".png", im)
        assert ok
        return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode()

    def chamar(self, acao, **dados):
        return self.api.tratar_serializado("/api/marca/" + acao, dict(sessao="qa", **dados))

    def test_upload_remocao_persistencia_e_protecao_reais(self):
        h,w=80,120
        y,x=np.mgrid[:h,:w]
        ref=np.stack((45+x,65+y,70+x//2+y//2),axis=-1).astype(np.uint8)
        m=np.zeros((h,w),np.uint8);m[32:42,52:60]=255
        prot=np.zeros_like(m);prot[32:42,52:54]=255
        im=ref.copy();im[m>0]=235
        up=self.chamar("enviar",imagem=self.b64(im),nome="sintetica.png")
        idx=up["idx"];p=self.root/"qa"
        original=p/f"{idx:02d}.png"
        antes=original.read_bytes()
        result=self.chamar("remover",idx=idx,defeito=self.b64(m),proteger=self.b64(prot),motor="auto",repetir=False,receitas=False)
        out=cv2.imread(str(p/f"{idx:02d}_limpa.png"))
        self.assertIsNotNone(out)
        self.assertTrue(result["candidatos"])
        self.assertEqual(original.read_bytes(),antes)
        state=json.loads((p/f"{idx:02d}.json").read_text())
        self.assertEqual(state["sha256_original_png"],hashlib.sha256(antes).hexdigest())
        self.assertTrue(np.array_equal(out[prot>0],im[prot>0]))
        allowed=cv2.dilate(np.where(prot>0,0,m).astype(np.uint8),self.api.MD._ker(4))>0
        allowed &= prot==0
        self.assertTrue(np.array_equal(out[~allowed],im[~allowed]))
        roi=(m>0)&(prot==0)
        mae=lambda a:float(np.abs(a[roi].astype(float)-ref[roi]).mean())
        self.assertLess(mae(out),mae(im))
        saved=(p/f"{idx:02d}_limpa.png").read_bytes()
        with self.assertRaises(ValueError):
            self.chamar("remover",idx=idx,defeito=self.b64(m),proteger="invalido!",motor="auto",repetir=False,receitas=False)
        self.assertEqual((p/f"{idx:02d}_limpa.png").read_bytes(),saved)
        self.assertEqual(original.read_bytes(),antes)

    def test_escanear_marca_sintetica_e_restaurar(self):
        # Marca de teste própria com transparência e original conhecido.
        h,w=100,180
        ref=np.full((h,w,3),70,np.uint8)
        truth=np.zeros((h,w),np.uint8)
        cv2.putText(truth,"CIS QA",(16,57),cv2.FONT_HERSHEY_SIMPLEX,.85,255,2,cv2.LINE_8)
        pin=cv2.dilate(truth,np.ones((13,13),np.uint8))
        im=ref.copy()
        im[truth>0]=180
        up=self.chamar("enviar",imagem=self.b64(im),nome="marca-sintetica.png")
        idx=up["idx"];p=self.root/"qa"
        original=p/f"{idx:02d}.png"
        antes=original.read_bytes()
        scan=self.chamar("escanear",idx=idx,pincel=self.b64(pin))
        detected=cv2.imread(str(p/f"{idx:02d}_marca.png"),cv2.IMREAD_GRAYSCALE)
        self.assertTrue(scan["partes"])
        self.assertIsNotNone(detected)
        self.assertTrue(detected.any())
        recall=float(((detected>0)&(truth>0)).sum()/(truth>0).sum())
        result=self.chamar("remover",idx=idx,motor="auto",repetir=False,receitas=False)
        out=cv2.imread(str(p/f"{idx:02d}_limpa.png"))
        roi=truth>0
        mae=lambda a:float(np.abs(a[roi].astype(float)-ref[roi]).mean())
        self.assertTrue(result["candidatos"])
        self.assertEqual(original.read_bytes(),antes)
        allowed=cv2.dilate(detected,self.api.MD._ker(4))>0
        self.assertTrue(np.array_equal(out[~allowed],im[~allowed]))
        self.assertLess(mae(out),mae(im))
        print("MARCA_SINTETICA_SCAN",json.dumps(dict(recall=round(recall,4),mae_antes=mae(im),mae_depois=mae(out),motor=result["relatorio"]["escolhido"],carimbo_detectado=bool(scan.get("carimbo") and not scan["carimbo"].get("erro")))),flush=True)

    def test_carimbo_real_protecao_e_resultado(self):
        ref=np.full((100,180,3),70,np.uint8)
        truth=np.zeros(ref.shape[:2],np.uint8)
        cv2.putText(truth,"CIS QA",(16,57),cv2.FONT_HERSHEY_SIMPLEX,.85,255,2,cv2.LINE_8)
        im=ref.copy();im[truth>0]=180
        pin=cv2.dilate(truth,np.ones((13,13),np.uint8))
        prot=np.zeros_like(truth);prot[:,15:25]=255
        idx=self.chamar("enviar",imagem=self.b64(im),nome="carimbo-qa.png")["idx"]
        p=self.root/"qa";original=p/f"{idx:02d}.png";antes=original.read_bytes()
        scan=self.chamar("escanear",idx=idx,pincel=self.b64(pin))
        self.assertFalse(scan["carimbo"].get("erro"),scan["carimbo"])
        result=self.chamar("remover",idx=idx,motor="carimbo",repetir=True,receitas=False,proteger=self.b64(prot))
        out=cv2.imread(str(p/f"{idx:02d}_limpa.png"))
        self.assertEqual(result["relatorio"]["escolhido"],"carimbo")
        self.assertTrue(np.array_equal(out[prot>0],im[prot>0]))
        self.assertEqual(original.read_bytes(),antes)
        roi=(truth>0)&(prot==0)
        mae=lambda a:float(np.abs(a[roi].astype(float)-ref[roi]).mean())
        print("CARIMBO_QA",json.dumps(dict(mae_antes=mae(im),mae_depois=mae(out),copias=result["relatorio"]["carimbo"]["copias"])),flush=True)
        self.assertLess(mae(out),mae(im))

    def test_lote_treze_uploads_independentes(self):
        # Mesmo tamanho de lote do histórico, mas imagens próprias sintéticas.
        for i in range(13):
            im=np.full((32,48,3),20+i*10,np.uint8)
            res=self.chamar("enviar",imagem=self.b64(im),nome=f"qa-{i+1}.png")
            self.assertEqual(res["idx"],i)
        p=self.root/"qa"
        self.assertEqual(self.api.lista(str(p)),list(range(13)))
        for i in range(13):
            original=p/f"{i:02d}.png"
            state=json.loads((p/f"{i:02d}.json").read_text())
            self.assertEqual(state["sha256_original_png"],hashlib.sha256(original.read_bytes()).hexdigest())
            self.assertTrue(np.all(cv2.imread(str(original))==20+i*10))

class TestSegundaReceita(unittest.TestCase):
    setUp = TestFluxoRealRestauracao.setUp
    b64 = staticmethod(TestFluxoRealRestauracao.b64)
    chamar = TestFluxoRealRestauracao.chamar

    def preparar(self):
        y,x=np.mgrid[:80,:112]
        ref=np.stack([40+x,50+y,30+x+y],axis=-1).astype(np.uint8)
        m=np.zeros(ref.shape[:2],np.uint8);m[29:43,46:60]=255
        im=ref.copy();im[m>0]=225;im[5,5]=250
        idx=self.chamar("enviar",imagem=self.b64(im))["idx"]
        p=self.root/"qa";a=p/f"{idx:02d}_limpa.png"
        base=im.copy();base[5,5]=ref[5,5]
        self.api._gravar_png(a,base)
        self.api._gravar_png(p/f"{idx:02d}_marca_total.png",m)
        return idx,a,ref,base,m

    def test_segunda_receita_preserva_primeira_e_recupera_gradiente(self):
        idx,a,ref,base,m=self.preparar()
        antes=a.read_bytes()
        original=(a.parent/f"{idx:02d}.png").read_bytes()
        with patch.object(self.api.CB,"tirar",side_effect=AssertionError("não deve repetir Carimbo")):
            res=self.chamar("acabamento",idx=idx,modo="anterior")
        self.assertFalse(res["aplicado"])
        self.assertEqual(set(res["candidatos"]),{"plano"})
        self.assertEqual(a.read_bytes(),antes)
        cand=res["candidatos"]["plano"]
        np.testing.assert_array_equal(cv2.imread(str(a.parent/f"{idx:02d}_acabamento_plano.png")),ref)
        out=self.chamar("aceitar_acabamento",idx=idx,variante="plano",base_sha=res["base_sha"],sha=cand["sha"])
        self.assertFalse(out["aprendizado"])
        np.testing.assert_array_equal(cv2.imread(str(a)),ref)
        self.assertEqual((a.parent/f"{idx:02d}.png").read_bytes(),original)
        hist=Path(self.api._pasta_historico(a))/(res["base_sha"]+".png")
        self.assertEqual(hist.read_bytes(),antes)

    def test_previa_obsoleta_nao_substitui_edicao_posterior(self):
        idx,a,ref,base,m=self.preparar()
        res=self.chamar("acabamento",idx=idx,modo="anterior")
        self.api._gravar_resultado(a,base+1)
        antes=a.read_bytes()
        with self.assertRaisesRegex(ValueError,"desatualizada"):
            self.chamar("aceitar_acabamento",idx=idx,variante="plano",base_sha=res["base_sha"],sha=res["candidatos"]["plano"]["sha"])
        self.assertEqual(a.read_bytes(),antes)

    def test_previa_marcada_preserva_protecao_e_entorno(self):
        idx,a,ref,base,m=self.preparar()
        prot=np.zeros_like(m);prot[35:38,50:53]=255
        antes=a.read_bytes()
        res=self.chamar("acabamento",idx=idx,modo="marcado",marcas=self.b64(m),proteger=self.b64(prot))
        self.assertTrue(res["candidatos"])
        allowed=(cv2.dilate(np.where(prot>0,0,m).astype(np.uint8),np.ones((3,3),np.uint8))>0)&(prot==0)
        for var in res["candidatos"]:
            out=cv2.imread(str(a.parent/f"{idx:02d}_acabamento_{var}.png"))
            np.testing.assert_array_equal(out[~allowed],base[~allowed])
        self.assertEqual(a.read_bytes(),antes)

    def test_exige_primeira_etapa(self):
        idx,a,ref,base,m=self.preparar()
        a.unlink()
        with self.assertRaisesRegex(ValueError,"primeira restauração"):
            self.chamar("acabamento",idx=idx,modo="anterior")


class TestTerceiraReceita(unittest.TestCase):
    setUp=TestSegundaReceita.setUp
    b64=staticmethod(TestSegundaReceita.b64)
    chamar=TestSegundaReceita.chamar
    preparar=TestSegundaReceita.preparar
    def test_qualidade_sequencial_e_historico(self):
        idx,a,ref,base,m=self.preparar()
        with self.assertRaisesRegex(ValueError,"segunda receita"):
            self.chamar("qualidade",idx=idx)
        segunda=self.chamar("acabamento",idx=idx,modo="anterior")
        cand=segunda["candidatos"]["plano"]
        self.chamar("aceitar_acabamento",idx=idx,variante="plano",base_sha=segunda["base_sha"],sha=cand["sha"])
        antes=a.read_bytes()
        with patch.object(self.api.CB,"tirar",side_effect=AssertionError("não deve repetir Carimbo")),patch.object(self.api.RT,"retocar",side_effect=AssertionError("não deve repetir acabamento")):
            q=self.chamar("qualidade",idx=idx,fator=2)
        self.assertEqual(a.read_bytes(),antes)
        self.assertFalse(q["aplicado"])
        self.assertEqual(q["info"]["segunda_etapa"],"avaliada")
        self.assertEqual(q["info"]["largura"],ref.shape[1]*2)
        self.chamar("aceitar_qualidade",idx=idx,base_sha=q["base_sha"],sha=q["sha"])
        self.assertEqual(cv2.imread(str(a)).shape,(ref.shape[0]*2,ref.shape[1]*2,3))
        self.assertEqual((Path(self.api._pasta_historico(a))/(q["base_sha"]+".png")).read_bytes(),antes)
        with self.assertRaisesRegex(ValueError,"já foi aplicada"):
            self.chamar("qualidade",idx=idx,fator=2)

    def test_qualidade_recusa_previa_obsoleta(self):
        idx,a,ref,base,m=self.preparar()
        q=self.chamar("qualidade",idx=idx,fator=1,pular_segunda=True)
        self.api._gravar_resultado(a,base+1)
        antes=a.read_bytes()
        with self.assertRaisesRegex(ValueError,"desatualizada"):
            self.chamar("aceitar_qualidade",idx=idx,base_sha=q["base_sha"],sha=q["sha"])
        self.assertEqual(a.read_bytes(),antes)

    def test_impulsos_isolados_sem_modificar_bordas_ou_protecao(self):
        import qualidade_foto as qf
        ref=np.full((40,60,3),90,np.uint8);ref[:,30:]=180
        im=ref.copy();im[12,12]=245;im[20,12]=245
        prot=np.zeros(im.shape[:2],np.uint8);prot[20,12]=255
        out,info=qf.melhorar(im,1,prot)
        esperado=im.copy();esperado[12,12]=90
        np.testing.assert_array_equal(out,esperado)
        self.assertEqual(info["pixels_isolados_corrigidos"],1)
        self.assertEqual(im[12,12,0],245)

    def test_qualidade_faixas_equivalem_limites_integrais(self):
        import qualidade_foto as qf
        rng=np.random.default_rng(2801)
        for h,w in ((1,3),(33,39),(65,81)):
            b=rng.integers(0,256,(h,w,3),dtype=np.uint8)
            mn=cv2.erode(b,np.ones((3,3),np.uint8))
            mx=cv2.dilate(b,np.ones((3,3),np.uint8))
            for f in (2,4):
                out=cv2.resize(b,(w*f,h*f),interpolation=cv2.INTER_LANCZOS4)
                esperado=np.minimum(np.maximum(out,cv2.resize(mn,(w*f,h*f),interpolation=cv2.INTER_NEAREST)),cv2.resize(mx,(w*f,h*f),interpolation=cv2.INTER_NEAREST))
                for linhas in (1,17,32):
                    c=out.copy()
                    qf._limitar_halos(c,mn,mx,f,linhas)
                    np.testing.assert_array_equal(c,esperado)

    def test_qualidade_protecao_ampliada_e_parametros_invalidos(self):
        import qualidade_foto as qf
        b=np.full((67,80,3),100,np.uint8)
        b[32,34]=240
        b[35,39]=220
        p=np.zeros(b.shape[:2],np.uint8);p[32,34]=255
        for f in (2,4):
            out,info=qf.melhorar(b,f,p)
            ref=cv2.resize(b,(80*f,67*f),interpolation=cv2.INTER_LANCZOS4)
            m=cv2.resize(cv2.dilate(p,np.ones((9,9),np.uint8)),(80*f,67*f),interpolation=cv2.INTER_NEAREST)>0
            np.testing.assert_array_equal(out[m],ref[m])
            self.assertEqual(info["pixels_isolados_corrigidos"],1)
        for f in (2.0,"2",np.bool_(True),None):
            with self.assertRaises(ValueError):qf.melhorar(b,f)
        for p in ([],np.full(b.shape[:2],np.nan),np.full(b.shape[:2],-1),np.full(b.shape[:2],"x")):
            with self.assertRaises(ValueError):qf.melhorar(b,1,p)

    def test_contornos_reduzem_ondulacao_em_degrau(self):
        import qualidade_foto as qf
        im=np.full((48,80,3),60,np.uint8)
        im[:,40:]=190
        # A contenção clássica já resolve o degrau simples. A transição
        # com um nível intermediário expõe a ondulação restante.
        im[:,39]=90
        for f in (2,4):
            for origem in (im,im.transpose(1,0,2).copy()):
                h,w=origem.shape[:2]
                a,_=qf.melhorar(origem,f)
                b,info=qf.melhorar(origem,f,modo="contornos")
                # Fora da transição entre centros de amostras, uma
                # superfície constante deve permanecer constante.
                ref=cv2.resize(origem,(w*f,h*f),interpolation=cv2.INTER_LINEAR)
                m=(ref[:,:,0]==60)|(ref[:,:,0]==190)
                err_a=int(np.abs(a[m].astype(int)-ref[m]).sum())
                err_b=int(np.abs(b[m].astype(int)-ref[m]).sum())
                self.assertGreater(err_a,0)
                self.assertEqual(err_b,0)
                self.assertGreater(info["pixels_limitados_contornos"],0)
                self.assertEqual(a.shape,b.shape)

    def test_contornos_preservam_protecao_e_modo_classico(self):
        import qualidade_foto as qf
        rng=np.random.default_rng(2901)
        im=rng.integers(30,220,(39,65,3),dtype=np.uint8)
        p=np.zeros(im.shape[:2],np.uint8);p[10:15,20:25]=255
        for f in (1,2,4):
            a,_=qf.melhorar(im,f,p)
            b,_=qf.melhorar(im,f,p,modo="classico")
            np.testing.assert_array_equal(a,b)
            c,_=qf.melhorar(im,f,p,modo="contornos")
            if f==1:
                np.testing.assert_array_equal(c,b)
            else:
                m=cv2.resize(cv2.dilate(p,np.ones((9,9),np.uint8)),(65*f,39*f),interpolation=cv2.INTER_NEAREST)>0
                np.testing.assert_array_equal(c[m],b[m])
        with self.assertRaises(ValueError):qf.melhorar(im,2,modo="invalido")

    def test_contornos_api_preserva_resultado_ate_aprovacao(self):
        idx,a,ref,base,m=self.preparar()
        antes=a.read_bytes()
        q=self.chamar("qualidade",idx=idx,fator=2,pular_segunda=True,modo="contornos")
        self.assertEqual(q["info"]["modo"],"contornos")
        self.assertFalse(q["aplicado"])
        self.assertEqual(a.read_bytes(),antes)
        self.chamar("aceitar_qualidade",idx=idx,base_sha=q["base_sha"],sha=q["sha"])
        self.assertEqual(cv2.imread(str(a)).shape,(ref.shape[0]*2,ref.shape[1]*2,3))

    def test_somente_ampliar_preserva_pontos_legitimos(self):
        import qualidade_foto as qf
        im=np.full((40,60,3),25,np.uint8)
        im[12,12]=240;im[25,35]=200
        original=im.copy()
        classico,_=qf.melhorar(im,1)
        self.assertFalse(np.array_equal(classico,im))
        out,info=qf.melhorar(im,1,modo="ampliar")
        np.testing.assert_array_equal(out,im)
        self.assertEqual(info["pixels_isolados_detectados"],2)
        self.assertEqual(info["pixels_isolados_corrigidos"],0)
        for f in (2,4):
            p=np.zeros(im.shape[:2],np.uint8);p[12,12]=255;p[25,35]=255
            # Comparar com ampliação da entrada sem remoção dos pontos.
            out,info=qf.melhorar(im,f,modo="ampliar")
            esperado=cv2.resize(im,(60*f,40*f),interpolation=cv2.INTER_LANCZOS4)
            qf._limitar_halos(esperado,cv2.erode(im,np.ones((3,3),np.uint8)),cv2.dilate(im,np.ones((3,3),np.uint8)),f)
            np.testing.assert_array_equal(out,esperado)
            protegido,_=qf.melhorar(im,f,p,modo="ampliar")
            m=cv2.resize(cv2.dilate(p,np.ones((9,9),np.uint8)),(60*f,40*f),interpolation=cv2.INTER_NEAREST)>0
            np.testing.assert_array_equal(protegido[m],cv2.resize(im,(60*f,40*f),interpolation=cv2.INTER_LANCZOS4)[m])
        np.testing.assert_array_equal(im,original)

    def test_somente_ampliar_api(self):
        idx,a,ref,base,m=self.preparar()
        antes=a.read_bytes()
        q=self.chamar("qualidade",idx=idx,fator=1,pular_segunda=True,modo="ampliar")
        self.assertEqual(q["info"]["modo"],"ampliar")
        self.assertFalse(q["info"]["correcao_isolados_ativa"])
        self.assertEqual(a.read_bytes(),antes)
        np.testing.assert_array_equal(cv2.imread(str(a.parent/f"{idx:02d}_qualidade.png")),base)

    def test_modo_combinado_preserva_pontos_e_limita_contornos(self):
        import qualidade_foto as qf
        im=np.full((48,80,3),60,np.uint8)
        im[:,40:]=190
        im[:,39]=90
        im[12,12]=240
        p=np.zeros(im.shape[:2],np.uint8);p[24:26,40:42]=255
        antes=im.copy()
        out,info=qf.melhorar(im,1,modo="ampliar_contornos")
        np.testing.assert_array_equal(out,im)
        self.assertEqual(info["pixels_isolados_detectados"],1)
        self.assertEqual(info["pixels_isolados_corrigidos"],0)
        for f in (2,4):
            a,_=qf.melhorar(im,f,modo="ampliar")
            esperado=a.copy()
            qf._limitar_contornos(esperado,im,f)
            b,info=qf.melhorar(im,f,modo="ampliar_contornos")
            np.testing.assert_array_equal(b,esperado)
            self.assertGreater(info["pixels_limitados_contornos"],0)
            self.assertFalse(info["correcao_isolados_ativa"])
            protegido,_=qf.melhorar(im,f,p,modo="ampliar_contornos")
            m=cv2.resize(cv2.dilate(p,np.ones((9,9),np.uint8)),(80*f,48*f),interpolation=cv2.INTER_NEAREST)>0
            np.testing.assert_array_equal(protegido[m],cv2.resize(im,(80*f,48*f),interpolation=cv2.INTER_LANCZOS4)[m])
        np.testing.assert_array_equal(im,antes)

    def test_modo_combinado_api_previa_e_historico(self):
        idx,a,ref,base,m=self.preparar()
        antes=a.read_bytes()
        q=self.chamar("qualidade",idx=idx,fator=2,pular_segunda=True,modo="ampliar_contornos")
        self.assertEqual(q["info"]["modo"],"ampliar_contornos")
        self.assertFalse(q["info"]["correcao_isolados_ativa"])
        self.assertFalse(q["aplicado"])
        self.assertEqual(a.read_bytes(),antes)
        self.chamar("aceitar_qualidade",idx=idx,base_sha=q["base_sha"],sha=q["sha"])
        self.assertEqual(cv2.imread(str(a)).shape,(ref.shape[0]*2,ref.shape[1]*2,3))
        self.assertEqual((Path(self.api._pasta_historico(a))/(q["base_sha"]+".png")).read_bytes(),antes)

    def test_dimensoes_e_limites(self):
        import qualidade_foto as qf
        im=np.full((20,30,3),90,np.uint8)
        for fator in (1,2,4):
            out,info=qf.melhorar(im,fator)
            self.assertEqual(out.shape,(20*fator,30*fator,3))
            self.assertTrue(np.all(out==90))
        for fator in (0,3,True):
            with self.assertRaises(ValueError):qf.melhorar(im,fator)
        with patch.object(qf,"MAX_PIXELS",100):
            with self.assertRaises(ValueError):qf.melhorar(im,2)


class TestQuartaReceita(unittest.TestCase):
    setUp=TestSegundaReceita.setUp
    b64=staticmethod(TestSegundaReceita.b64)
    chamar=TestSegundaReceita.chamar
    preparar=TestSegundaReceita.preparar

    def test_residuo_sintetico_e_protecao(self):
        import acabamento_residual as ar
        ref=np.full((80,112,3),100,np.uint8)
        ref[:,80:]=190
        m=np.zeros(ref.shape[:2],bool);m[20:50,30]=True;m[20:50,45]=True
        original=ref.copy();original[m]=150
        primeira=ref.copy();primeira[m]=110
        primeira[25:45,45]=90
        prot=np.zeros(m.shape,np.uint8);prot[30:35,30]=255
        out,info=ar.refinar(primeira,original,primeira,proteger=prot)
        self.assertGreater(info["pixels_alterados"],0)
        self.assertLess(np.abs(out[m].astype(float)-ref[m]).mean(),np.abs(primeira[m].astype(float)-ref[m]).mean())
        np.testing.assert_array_equal(out[~m],primeira[~m])
        np.testing.assert_array_equal(out[prot>0],primeira[prot>0])

    def test_auditoria_preserva_gradiente_natural_e_aceita_correcao(self):
        import acabamento_residual as ar
        y,x=np.mgrid[:80,:112]
        ref=np.stack([40+x,50+y,30+x+y],axis=-1).astype(np.uint8)
        m=np.zeros(ref.shape[:2],bool);m[20:40,30:34]=True
        prot=np.zeros_like(m)
        # Alteração indevida num gradiente limpo deve ser revertida.
        candidato=ref.copy();candidato[m]+=5
        out,info=ar.validar_candidato(ref,candidato,m,prot)
        np.testing.assert_array_equal(out,ref)
        self.assertEqual(info["pixels_recusados"],int(m.sum()))
        # Uma correção real no mesmo gradiente passa pelo auditor.
        base=ref.copy();base[m]+=10
        candidato=ref.copy()
        prot[25:30,31]=True
        out,info=ar.validar_candidato(base,candidato,m,prot)
        esperado=ref.copy();esperado[prot]=base[prot]
        np.testing.assert_array_equal(out,esperado)
        self.assertGreater(info["componentes_validadas"],0)

    def test_auditoria_recusa_textura_e_conserva_modo_legado(self):
        import acabamento_residual as ar
        y,x=np.mgrid[:80,:112]
        base=np.repeat(np.where((x+y)%12<6,200,45)[...,None],3,axis=2).astype(np.uint8)
        m=np.zeros(base.shape[:2],bool);m[20:40,30:34]=True
        candidato=base.copy();candidato[m]=120
        out,info=ar.validar_candidato(base,candidato,m,np.zeros_like(m))
        np.testing.assert_array_equal(out,base)
        self.assertEqual(info["componentes_recusadas"],1)
        flat=np.full_like(base,100)
        original=flat.copy();original[m]=150
        primeira=flat.copy();primeira[m]=110
        antigo,_=ar.refinar(primeira,original,primeira,modo="legado")
        novo,info=ar.refinar(primeira,original,primeira,modo="validado")
        self.assertGreater(info["pixels_alterados"],0)
        np.testing.assert_array_equal(novo,antigo)
        with self.assertRaises(ValueError):ar.refinar(primeira,original,primeira,modo="invalido")

    def test_auditoria_multiescala_recusa_artefato_oculto_pela_media(self):
        import acabamento_residual as ar
        m=np.zeros((64,80),bool);m[24:32,30:38]=True
        for f in (2,4):
            with self.subTest(fator=f):
                mask=np.repeat(np.repeat(m,f,axis=0),f,axis=1)
                base=np.full((64*f,80*f,3),100,np.uint8)
                base[mask]=110
                candidato=base.copy();candidato[mask]=100
                prot=np.zeros(mask.shape,bool)
                bom,info=ar.validar_candidato(base,candidato,m,prot)
                self.assertTrue(np.all(bom[mask]==100))
                # A média de cada bloco continua sendo 100, mas as amostras
                # individuais oscilam artificialmente entre 90 e 110.
                ruim=candidato.copy()
                for yy in range(0,f):
                    for xx in range(0,f):
                        v=ruim[yy::f,xx::f];v[m]=90 if xx%2==0 else 110
                np.testing.assert_array_equal(cv2.resize(ruim,(80,64),interpolation=cv2.INTER_AREA),cv2.resize(candidato,(80,64),interpolation=cv2.INTER_AREA))
                out,info=ar.validar_candidato(base,ruim,m,prot)
                np.testing.assert_array_equal(out,base)
                self.assertGreater(info["pixels_recusados_escala"],0)

    def test_auditoria_multiescala_protege_amostra_unica(self):
        import acabamento_residual as ar
        f=4;m=np.zeros((64,80),bool);m[24:32,30:38]=True
        mask=np.repeat(np.repeat(m,f,axis=0),f,axis=1)
        base=np.full((64*f,80*f,3),100,np.uint8);base[mask]=110
        candidato=base.copy();candidato[mask]=100
        prot=np.zeros(mask.shape,bool);prot[27*f+1,33*f+2]=True
        out,info=ar.validar_candidato(base,candidato,m,prot)
        np.testing.assert_array_equal(out[27*f:28*f,33*f:34*f],base[27*f:28*f,33*f:34*f])
        np.testing.assert_array_equal(out[~mask],base[~mask])
        self.assertTrue(np.all(out[25*f:26*f,31*f:32*f]==100))

    def test_auditoria_curva_valida_correcao_sem_apagar_curvatura(self):
        import acabamento_residual as ar
        y,x=np.mgrid[:64,:80]
        a=80+0.12*(x-39.5)**2+0.08*(y-31.5)**2
        ref=np.repeat(np.rint(np.minimum(a,250)).astype(np.uint8)[...,None],3,axis=2)
        m=np.zeros(ref.shape[:2],bool);m[27:37,35:45]=True
        prot=np.zeros_like(m);prot[30,39]=True
        base=ref.copy();base[m]+=10
        antigo,_=ar.validar_candidato(base,ref,m,prot)
        np.testing.assert_array_equal(antigo,base)
        novo,info=ar.validar_candidato(base,ref,m,prot,curvas=True)
        esperado=ref.copy();esperado[prot]=base[prot]
        np.testing.assert_array_equal(novo,esperado)
        self.assertGreater(info["componentes_curvas"],0)
        ruim=ref.copy();ruim[m]+=5
        out,_=ar.validar_candidato(ref,ruim,m,prot,curvas=True)
        np.testing.assert_array_equal(out,ref)

    def test_auditoria_curva_recusa_textura_e_amostragem_insuficiente(self):
        import acabamento_residual as ar
        y,x=np.mgrid[:64,:80]
        ref=np.repeat(np.where((x+y)%9<4,190,70)[...,None],3,axis=2).astype(np.uint8)
        m=np.zeros(ref.shape[:2],bool);m[27:37,35:45]=True
        ruim=ref.copy();ruim[m]=130
        out,info=ar.validar_candidato(ref,ruim,m,np.zeros_like(m),curvas=True)
        np.testing.assert_array_equal(out,ref)
        self.assertEqual(info["componentes_curvas"],0)
        self.assertIsNone(ar._referencia_curva(np.arange(20),np.arange(20),np.ones((20,3)),np.array([5]),np.array([5]),20.0))

    def test_auditoria_conta_resultado_apos_filtros(self):
        import acabamento_residual as ar
        m=np.zeros((64,80),bool);m[24:32,30:38]=True
        f=2;mask=np.repeat(np.repeat(m,f,axis=0),f,axis=1)
        base=np.full((128,160,3),100,np.uint8);base[mask]=110
        candidato=base.copy();candidato[mask]=100
        prot=np.zeros(mask.shape,np.uint8)
        out,info=ar.validar_candidato(base,candidato,m.astype(np.uint8)*255,prot)
        self.assertEqual(info["componentes_validadas"],1)
        self.assertEqual(info["componentes_recusadas"],0)
        self.assertEqual(info["referencias_aceitas"],1)
        # A média permanece correta, mas a oscilação deve reprovar
        # toda a componente no filtro de resolução integral.
        ruim=candidato.copy()
        for xx in (0,1):
            v=ruim[:,xx::2];v[np.repeat(m,2,axis=0)]=90 if xx==0 else 110
        out,info=ar.validar_candidato(base,ruim,m,prot)
        np.testing.assert_array_equal(out,base)
        self.assertEqual(info["referencias_aceitas"],1)
        self.assertEqual(info["componentes_validadas"],0)
        self.assertEqual(info["componentes_recusadas"],1)
        self.assertEqual(info["pixels_recusados"],int(np.any(ruim!=base,axis=2).sum()))

    def test_auditoria_valida_formatos_e_mascaras(self):
        import acabamento_residual as ar
        b=np.full((40,60,3),100,np.uint8)
        m=np.zeros((40,60),np.uint8);m[15:20,20:25]=255
        b[m>0]=110
        c=b.copy();c[m>0]=100
        p=np.zeros_like(m);p[16,22]=255
        out,info=ar.validar_candidato(b,c,m,p)
        esperado=c.copy();esperado[p>0]=b[p>0]
        np.testing.assert_array_equal(out,esperado)
        for candidato,suporte,prot in (
            (c.astype(float),m,p),(c[:20],m,p),(c,m[...,None],p),
            (c,m[:20],p),(c,m,p[:20]),(c,m.astype(float)*np.nan,p),
            (c,m,-p.astype(np.int16)),
        ):
            with self.subTest(forma=candidato.shape, suporte=suporte.shape, prot=prot.shape):
                with self.assertRaises(ValueError):
                    ar.validar_candidato(b,candidato,suporte,prot)

    def test_aplicacao_em_faixas_equivale_calculo_integral(self):
        import acabamento_residual as ar
        rng=np.random.default_rng(2701)
        for h,w in ((1,3),(65,81),(129,156),(256,320)):
            b=rng.integers(0,256,(h,w,3),dtype=np.uint8)
            corr=rng.uniform(-18,18,b.shape).astype(np.float32)
            m=rng.random((h,w))>.8
            esperado=np.where(m[...,None],np.rint(np.clip(b.astype(np.float32)-corr,0,255)).astype(np.uint8),b)
            antes=b.copy()
            for linhas in (1,17,64):
                np.testing.assert_array_equal(ar._aplicar_em_faixas(b,corr,m,linhas),esperado)
            np.testing.assert_array_equal(b,antes)

    def test_refinar_recusa_protecao_malformada(self):
        import acabamento_residual as ar
        im=np.full((20,32,3),100,np.uint8)
        for p in ([],np.zeros((20,32,1)),np.full((20,32),np.nan),np.full((20,32),-1),np.full((20,32),"x")):
            with self.subTest(tipo=type(p).__name__):
                with self.assertRaises(ValueError):
                    ar.refinar(im,im,im,proteger=p,modo="validado")

    def test_reducao_preserva_amostra_protegida_na_geracao(self):
        import acabamento_residual as ar
        ref=np.full((40,60,3),100,np.uint8)
        primeira=ref.copy();primeira[10:30,25]=110
        original=ref.copy();original[10:30,25]=150
        base=cv2.resize(primeira,(240,160),interpolation=cv2.INTER_NEAREST)
        prot=np.zeros(base.shape[:2],np.uint8);prot[15*4+1,25*4+2]=255
        _,sem=ar.refinar(base,original,primeira,modo="validado")
        out,com=ar.refinar(base,original,primeira,proteger=prot,modo="validado")
        self.assertGreater(sem["pixels_elegiveis"],com["pixels_elegiveis"])
        np.testing.assert_array_equal(out[15*4:16*4,25*4:26*4],base[15*4:16*4,25*4:26*4])

    def test_quarta_etapa_historico_e_previa(self):
        idx,a,ref,base,m=self.preparar()
        with self.assertRaisesRegex(ValueError,"terceira receita"):
            self.chamar("residual",idx=idx)
        s=self.chamar("acabamento",idx=idx,modo="anterior")
        self.chamar("aceitar_acabamento",idx=idx,variante="plano",base_sha=s["base_sha"],sha=s["candidatos"]["plano"]["sha"])
        q=self.chamar("qualidade",idx=idx,fator=2)
        self.chamar("aceitar_qualidade",idx=idx,base_sha=q["base_sha"],sha=q["sha"])
        antes=a.read_bytes()
        r=self.chamar("residual",idx=idx)
        self.assertFalse(r["aplicado"])
        self.assertEqual(a.read_bytes(),antes)
        self.assertEqual(cv2.imread(str(a.parent/f"{idx:02d}_residual.png")).shape,(ref.shape[0]*2,ref.shape[1]*2,3))
        self.chamar("aceitar_residual",idx=idx,base_sha=r["base_sha"],sha=r["sha"])
        self.assertEqual((Path(self.api._pasta_historico(a))/(r["base_sha"]+".png")).read_bytes(),antes)


class TestLimitesCarimbo(unittest.TestCase):
    setUp = TestFluxoRealRestauracao.setUp
    b64 = staticmethod(TestFluxoRealRestauracao.b64)
    chamar = TestFluxoRealRestauracao.chamar

    def test_protecao_final_direta_do_motor(self):
        import carimbo as cb
        im=np.full((24,32,3),80,np.uint8)
        prot=np.zeros(im.shape[:2],np.uint8);prot[5:9,5:9]=255
        bruto=np.full_like(im,120)
        for acabamento in (False,True):
            with self.subTest(acabamento=acabamento),patch.dict(cb.CONF,{"risquinho10":acabamento}),patch.object(cb,"_tirar_base",return_value=(bruto.copy(),{"mascara":np.full_like(prot,255)})),patch("risquinho_marca.acabar",return_value=(np.full_like(im,150),{"px":1})):
                out,info=cb.tirar(im,{"ach":[]},proteger=prot)
                self.assertTrue(np.array_equal(out[prot>0],im[prot>0]))
                self.assertTrue(np.all(out[prot==0]==(150 if acabamento else 120)))
                self.assertFalse(info["mascara"][prot>0].any())
                self.assertTrue(info["mascara"][prot==0].all())

    def test_varredura_isolada_limita_motor_e_mascara(self):
        im=np.full((24,32,3),80,np.uint8)
        idx=self.chamar("enviar",imagem=self.b64(im))["idx"]
        p=self.root/"qa"
        (p/f"{idx:02d}_carimbo.npz").touch()
        ac={"T":np.ones((6,6),np.float32),"ach":[{"x":8,"y":6},{"x":24,"y":16}]}
        prot=np.zeros(im.shape[:2],np.uint8);prot[7,9]=255
        allowed=np.zeros(im.shape[:2],bool);allowed[6:12,8:14]=True;allowed &= prot==0
        # Simula um acabamento que modifica a imagem inteira e omite sua máscara.
        inf={"mascara":np.zeros(im.shape[:2],np.uint8),"copias":[{"pct":100,"parcial":False,"forca":.3}],"opacos":0,"segundos":0.}
        with patch.object(self.api.CB,"carregar",return_value=ac),patch.object(self.api.CB,"tirar",return_value=(im+10,inf)) as tirar:
            res=self.chamar("remover",idx=idx,foco=[8,6,6,6],proteger=self.b64(prot),receitas=False)
            self.assertEqual(len(tirar.call_args.args[1]["ach"]),1)
            np.testing.assert_array_equal(tirar.call_args.kwargs["proteger"]==0,allowed)
        out=cv2.imread(str(p/f"{idx:02d}_limpa.png"))
        mask=cv2.imread(str(p/f"{idx:02d}_marca_total.png"),cv2.IMREAD_GRAYSCALE)
        np.testing.assert_array_equal(np.any(out!=im,axis=2),allowed)
        np.testing.assert_array_equal(mask>0,allowed)
        self.assertEqual(res["relatorio"]["pixels_alterados"],int(allowed.sum()))

    def test_foco_invalido_nao_substitui_resultado(self):
        im=np.full((24,32,3),80,np.uint8)
        idx=self.chamar("enviar",imagem=self.b64(im))["idx"]
        p=self.root/"qa";a=p/f"{idx:02d}_limpa.png"
        self.api._gravar_png(a,im+10)
        antes=a.read_bytes()
        (p/f"{idx:02d}_carimbo.npz").touch()
        for foco in ([8,6,-1,6],[100,100,4,4],[0,0,float("nan"),4],[0,0,4]):
            with self.subTest(foco=foco),patch.object(self.api.CB,"carregar",return_value={}),patch.object(self.api.CB,"tirar") as tirar:
                with self.assertRaises(ValueError):
                    self.chamar("remover",idx=idx,foco=foco,receitas=False)
                tirar.assert_not_called()
                self.assertEqual(a.read_bytes(),antes)


class TestPreservacaoResultado(unittest.TestCase):
    def test_versoes_deduplicadas_e_recuperacao_real(self):
        import marca_api as api
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"qa";p.mkdir()
            original=np.full((12,16,3),100,np.uint8)
            a=p/"00_limpa.png"
            api._gravar_png(p/"00.png",original)
            api._gravar_resultado(a,original)
            antes=a.read_bytes()
            sha=hashlib.sha256(antes).hexdigest()
            api._gravar_resultado(a,original+10)
            api._gravar_resultado(a,original+10)
            with patch.object(api,"BASE",tmp),patch.object(api,"_AQUECIDO",True),patch.object(api.OF,"iniciar"),patch.object(api.OF,"avisar_uso"):
                res=api.tratar_serializado("/api/marca/historico_resultados",dict(sessao="qa",idx=0))
                self.assertEqual(len(res["versoes"]),2)
                self.assertIn(sha,[x["sha"] for x in res["versoes"]])
                api.tratar_serializado("/api/marca/restaurar_versao",dict(sessao="qa",idx=0,sha=sha))
                self.assertEqual(a.read_bytes(),antes)
                with self.assertRaises(ValueError):
                    api.tratar_serializado("/api/marca/restaurar_versao",dict(sessao="qa",idx=0,sha="../00"))
            self.assertTrue(np.array_equal(cv2.imread(str(p/"00.png")),original))

    def test_carimbo_sem_alteracao_preserva_resultado_anterior(self):
        import marca_api as api
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"qa";p.mkdir()
            im=np.full((12,16,3),100,np.uint8)
            api._gravar_png(p/"00.png",im)
            arq=p/"00_limpa.png"
            api._gravar_png(arq,im+10)
            antes=arq.read_bytes()
            (p/"00_carimbo.npz").touch()
            with patch.object(api,"BASE",tmp),patch.object(api,"_AQUECIDO",True),patch.object(api.OF,"iniciar"),patch.object(api.OF,"avisar_uso"),patch.object(api.CB,"carregar",return_value={}),patch.object(api.CB,"tirar",return_value=(im.copy(),{"mascara":np.zeros(im.shape[:2],np.uint8)})):
                with self.assertRaisesRegex(ValueError,"não produziu alterações"):
                    api.tratar_serializado("/api/marca/remover",dict(sessao="qa",idx=0,motor="carimbo"))
            self.assertEqual(arq.read_bytes(),antes)

    def test_resultado_invalido_nao_sobrescreve(self):
        import marca_api as api
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"00_limpa.png"
            api._gravar_png(a,np.zeros((4,5,3),np.uint8))
            antes=a.read_bytes()
            with self.assertRaises(ValueError):
                api._gravar_resultado(a,np.zeros((4,5),np.float32))
            self.assertEqual(a.read_bytes(),antes)


class TestCandidatosInvalidos(unittest.TestCase):
    def test_um_motor_invalido_nao_interrompe_os_outros(self):
        import restaurador as rs
        im=np.full((40,50,3),80,np.uint8)
        m=np.zeros((40,50),np.uint8);m[15:20,20:25]=255
        im[m>0]=200
        with patch.object(rs,"seletor",return_value=SimpleNamespace(treinado=False)),patch.object(rs,"receita_para",return_value=None),patch.object(rs,"rostos",return_value=[]),patch.dict(rs.FUNCS,{"camada":lambda *a: (np.zeros((1,2,3),np.uint8),m)}):
            j,rel,cands=rs.restaurar(im,m,motores=["camada","telea"])
        self.assertEqual(rel["escolhido"],"telea")
        self.assertIn("camada",rel["diagnostico_motores"])
        self.assertEqual(set(cands),{"telea"})

class TestCoberturaReferencia(unittest.TestCase):
    def test_referencia_parcial_nao_tem_prioridade_de_cobertura_total(self):
        import restaurador as rs
        im=np.full((40,50,3),80,np.uint8)
        m=np.zeros((40,50),np.uint8);m[15:20,20:25]=255
        im[m>0]=200
        j=im.copy();j[m>0]=80
        t=np.where(m>0,rs.ESTIM,0).astype(np.uint8)
        for total in (False,True):
            tv=np.zeros_like(m)
            if total:tv[m>0]=rs.RECUP
            else:tv[15,20]=rs.RECUP
            with self.subTest(total=total),patch.object(rs,"seletor",return_value=SimpleNamespace(treinado=True,nota=lambda *a:1.)),patch.object(rs,"receita_para",return_value=None),patch.object(rs,"rostos",return_value=[]),patch.dict(rs.FUNCS,{"telea":lambda *a:(j,t),"varias_fotos":lambda *a:(j,tv)}):
                _,rel,_=rs.restaurar(im,m,motores=["telea","varias_fotos"])
            self.assertEqual(rel["escolhido"],"varias_fotos" if total else "telea")


class TestComparacaoSemTreino(unittest.TestCase):
    setUp = TestFluxoRealRestauracao.setUp
    b64 = staticmethod(TestFluxoRealRestauracao.b64)
    chamar = TestFluxoRealRestauracao.chamar

    def test_comparacao_nao_ensina(self):
        im=np.full((24,32,3),80,np.uint8)
        idx=self.chamar("enviar",imagem=self.b64(im))["idx"]
        p=self.root/"qa"
        self.api._gravar_png(p/f"{idx:02d}_camada~borda_larga.png",im+10)
        with patch.object(self.api.RS,"lembrar") as lembrar,patch.object(self.api.RS,"ensinar_variante") as ensinar,patch.object(self.api.RM,"votar") as votar:
            res=self.chamar("escolher",idx=idx,motor="camada~borda_larga",ensinar=False)
            self.assertFalse(res["aprendizado"])
            lembrar.assert_not_called()
            ensinar.assert_not_called()
            votar.assert_not_called()
        self.assertTrue(np.array_equal(cv2.imread(str(p/f"{idx:02d}_limpa.png")),im+10))
        self.assertEqual(self.api._estado(str(p),idx)["escolhido"],"camada~borda_larga")

    def test_aprovacao_explicita_ensina(self):
        im=np.full((24,32,3),80,np.uint8)
        idx=self.chamar("enviar",imagem=self.b64(im))["idx"]
        p=self.root/"qa"
        self.api._gravar_png(p/f"{idx:02d}_camada~borda_larga.png",im+10)
        with patch.object(self.api.RS,"lembrar",return_value={"experiencias":1}) as lembrar,patch.object(self.api.RS,"ensinar_variante") as ensinar:
            res=self.chamar("escolher",idx=idx,motor="camada~borda_larga",ensinar=True)
            self.assertTrue(res["aprendizado"])
            lembrar.assert_called_once_with({},"camada~borda_larga",[],nota="")
            ensinar.assert_called_once_with("","camada~borda_larga",True)

    def test_reprovacao_explicita_preserva_imagem(self):
        im=np.full((24,32,3),80,np.uint8)
        idx=self.chamar("enviar",imagem=self.b64(im))["idx"]
        p=self.root/"qa";a=p/f"{idx:02d}_limpa.png"
        self.api._gravar_png(a,im+10)
        antes=a.read_bytes()
        with patch.object(self.api.RS,"lembrar",return_value={"experiencias":1}) as lembrar,patch.object(self.api.RS,"ensinar_variante") as ensinar:
            res=self.chamar("escolher",idx=idx,motor="",ensinar=True,recusados=["camada~borda_larga"])
            self.assertTrue(res["aprendizado"])
            lembrar.assert_called_once_with({},None,["camada~borda_larga"],nota="")
            ensinar.assert_called_once_with("","camada~borda_larga",False)
        self.assertEqual(a.read_bytes(),antes)


class TestRetoqueSeguro(unittest.TestCase):
    setUp = TestFluxoRealRestauracao.setUp
    b64 = staticmethod(TestFluxoRealRestauracao.b64)
    chamar = TestFluxoRealRestauracao.chamar
    def preparar(self):
        im=np.full((24,32,3),80,np.uint8)
        idx=self.chamar("enviar",imagem=self.b64(im))["idx"]
        p=self.root/"qa";a=p/f"{idx:02d}_limpa.png"
        base=np.repeat(np.repeat(im,2,axis=0),2,axis=1)
        base[20:28,26:34]=200
        self.api._gravar_resultado(a,base)
        m=np.zeros(im.shape[:2],np.uint8);m[10:14,13:17]=255
        prot=np.zeros_like(m);prot[11:13,14:15]=255
        return idx,a,base,m,prot

    def test_retoque_resolucao_e_protecao(self):
        idx,a,base,m,prot=self.preparar()
        # Exercise the actual classical retouch engine and the API.
        res=self.chamar("retocar",idx=idx,marcas=self.b64(m),proteger=self.b64(prot),variante="entorno")
        out=cv2.imread(str(a))
        self.assertEqual(out.shape,base.shape)
        allowed=(cv2.dilate(np.repeat(np.repeat(m,2,axis=0),2,axis=1),np.ones((3,3),np.uint8))>0)
        allowed &= np.repeat(np.repeat(prot,2,axis=0),2,axis=1)==0
        self.assertTrue(np.array_equal(out[~allowed],base[~allowed]))
        self.assertTrue(res["aceito"])
        self.chamar("desfazer_retoque",idx=idx)
        self.assertTrue(np.array_equal(cv2.imread(str(a)),base))

    def test_previa_nao_substitui_resultado(self):
        idx,a,base,m,prot=self.preparar()
        antes=a.read_bytes()
        res=self.chamar("retocar",idx=idx,marcas=self.b64(m),variante="entorno",aceitar=False)
        self.assertFalse(res["aceito"])
        self.assertIn("_retoque_entorno.png",res["resultado"])
        self.assertEqual(a.read_bytes(),antes)

    def test_desfazer_nao_substitui_edicao_posterior(self):
        idx,a,base,m,prot=self.preparar()
        self.chamar("retocar",idx=idx,marcas=self.b64(m),variante="entorno")
        self.api._gravar_resultado(a,base+1)
        antes=a.read_bytes()
        with self.assertRaisesRegex(ValueError,"mudou depois"):
            self.chamar("desfazer_retoque",idx=idx)
        self.assertEqual(a.read_bytes(),antes)

    def test_desfazer_recusa_historico_corrompido(self):
        idx,a,base,m,prot=self.preparar()
        self.chamar("retocar",idx=idx,marcas=self.b64(m),variante="entorno")
        antes=a.read_bytes()
        estado=self.api._estado(str(a.parent),idx)
        src=Path(self.api._pasta_historico(a))/(estado["retoque_anterior_sha"]+".png")
        src.write_bytes(b"arquivo danificado")
        with self.assertRaisesRegex(ValueError,"corrompida"):
            self.chamar("desfazer_retoque",idx=idx)
        self.assertEqual(a.read_bytes(),antes)

    def test_copia_historica_corrompida_reparada_com_bytes_conhecidos(self):
        idx,a,base,m,prot=self.preparar()
        antes=a.read_bytes()
        sha=self.api._arquivar_resultado(a)
        src=Path(self.api._pasta_historico(a))/(sha+".png")
        src.write_bytes(b"danificado")
        self.api._gravar_resultado(a,base+1)
        self.assertEqual(src.read_bytes(),antes)
        self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),sha)

    def test_falha_ao_gravar_novo_retoque_nao_perde_desfazer(self):
        idx,a,base,m,prot=self.preparar()
        self.chamar("retocar",idx=idx,marcas=self.b64(m),variante="entorno")
        antes=a.read_bytes()
        with patch.object(self.api.RT,"retocar",return_value=(np.full(base.shape,42,np.uint8),{})),patch.object(self.api,"_gravar_resultado",side_effect=OSError("disco")):
            with self.assertRaisesRegex(OSError,"disco"):
                self.chamar("retocar",idx=idx,marcas=self.b64(m),variante="entorno")
        self.assertEqual(a.read_bytes(),antes)
        self.chamar("desfazer_retoque",idx=idx)
        self.assertTrue(np.array_equal(cv2.imread(str(a)),base))

    def test_primeiro_retoque_desfaz_para_original_exato(self):
        idx,a,base,m,prot=self.preparar()
        a.unlink()
        original=a.parent/f"{idx:02d}.png"
        antes=original.read_bytes()
        im=cv2.imread(str(original))
        with patch.object(self.api.RT,"retocar",return_value=(np.full(im.shape,42,np.uint8),{})):
            res=self.chamar("retocar",idx=idx,marcas=self.b64(m),variante="entorno")
        self.assertTrue(res["aceito"])
        self.chamar("desfazer_retoque",idx=idx)
        self.assertEqual(a.read_bytes(),antes)
        self.assertEqual(original.read_bytes(),antes)

    def test_reserva_direcional_escolhe_menor_custo_sem_mudar_principal(self):
        import restaurar_cena as rc
        sel=np.array([True,True,False,True])
        c0=np.array([9.,np.inf,np.inf,np.inf],np.float32)
        v0=np.full((4,3),77,np.float32)
        a0=np.full(4,135,np.float32)
        opcoes=[
            (0.,np.array([1.,8.,2.,np.inf],np.float32),np.full((4,3),80,np.float32)),
            (45.,np.array([2.,3.,1.,np.inf],np.float32),np.full((4,3),30,np.float32)),
            (90.,np.array([3.,3.,0.,6.],np.float32),np.full((4,3),60,np.float32)),
        ]
        for melhor,esperado in ((False,8.),(True,3.)):
            c,v,a=c0.copy(),v0.copy(),a0.copy()
            rc._direcao_reserva(sel,c,v,a,opcoes,melhor_reserva=melhor)
            self.assertEqual(c[0],9.)
            self.assertEqual(v[0,0],77.)
            self.assertEqual(c[1],esperado)
            self.assertEqual(v[1,0],30. if melhor else 80.)
            self.assertEqual(a[1],45. if melhor else 0.)
            self.assertTrue(np.isinf(c[2]))
            self.assertEqual(c[3],6.)

    def test_reserva_direcional_custo_independente_da_ordem(self):
        import restaurar_cena as rc
        rng=np.random.default_rng(731)
        for _ in range(100):
            custos=rng.uniform(0,100,(4,24)).astype(np.float32)
            custos[rng.random(custos.shape)<.3]=np.inf
            sel=rng.random(24)>.2
            c0=np.where(rng.random(24)<.3,10.,np.inf).astype(np.float32)
            ops=[(float(i),custos[i],np.full((24,3),i,np.float32)) for i in range(4)]
            exp=np.where(sel & ~np.isfinite(c0),custos.min(axis=0),c0)
            for alternativas in (ops,ops[::-1]):
                c,v,a=c0.copy(),np.zeros((24,3),np.float32),np.zeros(24,np.float32)
                rc._direcao_reserva(sel,c,v,a,alternativas,melhor_reserva=True)
                np.testing.assert_array_equal(c,exp)

    def test_plano_reconstroi_gradiente_e_preserva_entorno(self):
        import retoque_marca as rt
        y,x=np.mgrid[:80,:112]
        ref=np.stack([40+x,50+y,30+x+y],axis=-1).astype(np.uint8)
        m=np.zeros(ref.shape[:2],bool);m[29:43,46:60]=True
        im=ref.copy();im[m]=225
        out,info=rt.retocar(im,m,"plano")
        self.assertEqual(info["componentes_aceitos"],1)
        np.testing.assert_array_equal(out,ref)
        self.assertTrue(np.all(im[m]==225))
        anterior,_=rt.retocar(im,m,"entorno")
        self.assertGreater(np.abs(anterior[m].astype(float)-ref[m]).mean(),0)

    def test_plano_recusa_textura_borda_e_preserva_modo_legado(self):
        import retoque_marca as rt
        y,x=np.mgrid[:80,:112]
        ref=np.repeat(np.where((x+y)%12<6,200,45)[...,None],3,axis=2).astype(np.uint8)
        m=np.zeros(ref.shape[:2],bool);m[29:43,46:60]=True
        im=ref.copy();im[m]=120
        out,info=rt.retocar(im,m,"plano")
        self.assertEqual(info["componentes_recusados"],1)
        np.testing.assert_array_equal(out,im)
        m[:]=False;m[:8,:10]=True
        out,info=rt.retocar(np.full_like(im,80),m,"plano")
        self.assertEqual(info["componentes_recusados"],1)
        with patch.object(rt,"_ler",return_value={"placar":{"lados":-4,"lados_liso":-2,"entorno":-1}}):
            self.assertEqual(rt.ordem(),["entorno","lados_liso","lados","plano"])

    def test_bancada_retoque_superficies(self):
        import retoque_marca as rt
        y,x=np.mgrid[:64,:96]
        refs={
            "gradiente":np.stack([40+x,50+y,60+(x+y)//2],axis=-1).astype(np.uint8),
            "faixas":np.repeat(np.where(y%12<3,220,45)[...,None],3,axis=2).astype(np.uint8),
            "diagonais":np.repeat(np.where((x+y)%16<4,200,55)[...,None],3,axis=2).astype(np.uint8),
        }
        m=np.zeros((64,96),bool);m[29:35,42:48]=True
        allowed=cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8))>0
        rows=[]
        for nome,ref in refs.items():
            im=ref.copy();im[m]=120
            before=im.copy()
            for var in rt.VARIANTES:
                with self.subTest(superficie=nome,variante=var):
                    out,_=rt.retocar(im,m,var)
                    self.assertEqual(out.shape,ref.shape)
                    self.assertEqual(out.dtype,np.uint8)
                    self.assertTrue(np.array_equal(im,before))
                    self.assertTrue(np.array_equal(out[~allowed],im[~allowed]))
                    mae=lambda a:round(float(np.abs(a[m].astype(float)-ref[m]).mean()),4)
                    rows.append(dict(superficie=nome,variante=var,mae_antes=mae(im),mae_depois=mae(out)))
        print("RETOQUE_SUPERFICIES",json.dumps(rows),flush=True)

    def test_configuracao_direcional_nao_vaza(self):
        import retoque_marca as rt
        img=np.full((24,32,3),80,np.uint8);m=np.zeros(img.shape[:2],bool);m[10:14,13:17]=True
        with patch.dict(rt.RC.CONF_RC,{"translada":False}),patch.object(rt.RC,"preencher_direcional",side_effect=RuntimeError("simulada")) as f:
            with self.assertRaises(RuntimeError):rt.retocar(img,m,"lados")
            self.assertTrue(f.call_args.kwargs["translada"])
            self.assertFalse(rt.RC.CONF_RC["translada"])

class TestFalhasBancada100k(unittest.TestCase):
    def test_dimensoes_numpy_sem_overflow(self):
        import imagem_robusta as ir
        with self.assertRaises(ValueError):
            ir._validar_dimensoes(np.int32(70000),np.int32(70000))
        ir._validar_dimensoes(np.int32(3000),np.int32(2000))

    def test_consenso_candidato_incompativel(self):
        import restaurador as rs
        a={str(i):(np.zeros((4,5,3),np.uint8),np.zeros((4,5),np.uint8)) for i in range(3)}
        a["0"]=(np.zeros((4,6,3),np.uint8),a["0"][1])
        self.assertIsNone(rs.consenso(a,{k:1. for k in a}))

    def test_fechamento_nao_invade_lacuna_do_pincel(self):
        import marca_dagua as md
        im=np.full((24,32,3),50,np.uint8)
        pin=np.zeros((24,32),np.uint8);pin[8:15,10:17]=255;pin[11,13]=0
        im[pin>0]=220
        r=md.escanear(im,pin)
        self.assertTrue(r["mascara"].any())
        self.assertFalse(r["mascara"][pin==0].any())

class TestAPI(unittest.TestCase):
    def test_lista_indices_canonicos(self):
        tree = ast.parse((ROOT / "marca_api.py").read_text(encoding="utf-8"))
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "lista")
        env = dict(os=os, re=re)
        exec(compile(ast.Module(body=[node], type_ignores=[]), "marca_api.py", "exec"), env)
        with tempfile.TemporaryDirectory() as d:
            for name in ("00.png", "09.png", "99.png", "100.png", "101.png", "100_limpa.png", "001.png", "02.jpg"):
                (Path(d) / name).touch()
            (Path(d) / "102.png").mkdir()
            self.assertEqual(env["lista"](d), [0, 9, 99, 100, 101])

    def test_sintaxe(self):
        for name in ("marca_api.py", "restaurador.py"):
            ast.parse((ROOT / name).read_text(encoding="utf-8"))


class TestRestaurador(unittest.TestCase):
    def setUp(self):
        import restaurador as rs
        self.rs = rs
        y, x = np.mgrid[:80, :120]
        self.original = np.stack([40+x, 30+y, 20+x+y], axis=-1).astype(np.uint8)
        self.mask = np.zeros((80, 120), np.uint8)
        self.mask[24:45, 35:70] = 255
        self.img = self.original.copy()
        self.img[self.mask > 0] = 255
        self.prot = np.zeros_like(self.mask)
        self.prot[20:50, 48:54] = 255

    def test_mascara_vazia_ou_protegida(self):
        for m, p in ((np.zeros_like(self.mask), None), (self.mask, self.mask)):
            out, rel, cand = self.rs.restaurar(self.img, m, proteger=p)
            self.assertTrue(np.array_equal(out, self.img))
            self.assertIsNone(rel["escolhido"])
            self.assertEqual(cand, {})

    def test_motores_classicos_e_protecao(self):
        rs = self.rs
        before = self.img.copy()
        with patch.object(rs, "seletor", return_value=SimpleNamespace(treinado=False)), patch.object(rs, "receita_para", return_value=None), patch.object(rs, "rostos", return_value=[]):
            out, rel, cand = rs.restaurar(self.img, self.mask, proteger=self.prot, motores=["telea", "ns"])
        self.assertIn(rel["escolhido"], ("telea", "ns"))
        self.assertEqual(set(cand), {"telea", "ns"})
        allowed = cv2.dilate(np.where(self.prot > 0, 0, self.mask).astype(np.uint8), rs.MD._ker(4)) > 0
        allowed &= self.prot == 0
        for j, tipo in cand.values():
            self.assertTrue(np.array_equal(j[~allowed], before[~allowed]))
            self.assertFalse(tipo[~allowed].any())
        self.assertTrue(np.array_equal(out[~allowed], before[~allowed]))
        self.assertTrue(np.array_equal(self.img, before))

    def test_variantes_nao_alteram_protegidos(self):
        rs = self.rs
        fake = (np.zeros_like(self.img), np.ones_like(self.mask))
        with patch.object(rs, "VARIANTES", {"teste": {}}), patch.object(rs, "_camada", return_value=fake):
            cand, _, _ = rs.variantes(self.img, self.mask, proteger=self.prot)
        j, tipo = cand["camada~teste"]
        self.assertTrue(np.array_equal(j[self.prot > 0], self.img[self.prot > 0]))
        self.assertFalse(tipo[self.prot > 0].any())


if __name__ == "__main__":
    unittest.main()
