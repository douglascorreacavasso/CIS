"""Regressões da API e do restaurador; rodar na raiz do CIS com unittest."""
import ast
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
