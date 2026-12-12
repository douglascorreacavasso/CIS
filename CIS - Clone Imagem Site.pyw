# (12/11, Douglas) abre o CIS sem janela preta (duplo clique: o Windows usa o pythonw).
import os, runpy, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.argv = ["cis.py"] + sys.argv[1:]
runpy.run_path("cis.py", run_name="__main__")
