"""Regression fixture: native link progress text, no network or CIS mutation."""
import io, os, subprocess, sys, unittest

MESSAGE = "link: fixture \u2192 2 arquivos, 0 falhas, 0.0 MB"

class ProgressEncoding(unittest.TestCase):
    def test_cp1252_reproduces_original_failure(self):
        stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
        with self.assertRaises(UnicodeEncodeError):
            print(MESSAGE, file=stream)

    def test_utf8_child_preserves_progress_and_completes(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8:backslashreplace")
        proc = subprocess.run([sys.executable, "-X", "utf8", "-c",
            "print(" + repr(MESSAGE) + "); print('COMPLETE')"],
            env=env, capture_output=True, check=True)
        self.assertEqual(proc.stdout.decode("utf-8").splitlines(),
                         [MESSAGE, "COMPLETE"])

    def test_forced_cp1252_child_reproduces_failure(self):
        env = dict(os.environ, PYTHONIOENCODING="cp1252:strict")
        proc = subprocess.run([sys.executable, "-X", "utf8", "-c",
            "print(" + repr(MESSAGE) + "); print('COMPLETE')"],
            env=env, capture_output=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn(b"COMPLETE", proc.stdout)
        self.assertIn(b"UnicodeEncodeError", proc.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
