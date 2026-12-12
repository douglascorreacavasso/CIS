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
