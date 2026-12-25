"""Optional CIS local window; attaches existing loopback only. Does not start/modify CIS or browser profiles."""
from pathlib import Path
import socket,sys
import webview
from janela_integrada import ControlesJanela

URL="http://127.0.0.1:8765/"
def main():
    try:
        with socket.create_connection(("127.0.0.1",8765),timeout=.6):pass
    except OSError:
        print("Servidor CIS local não disponível. Abra o CIS original antes de usar esta janela opcional.",file=sys.stderr);return 2
    profile=Path(__file__).resolve().parent/"webview-preview"
    api=ControlesJanela()
    w=webview.create_window("CIS — janela opcional",URL,width=1500,height=920,min_size=(1024,680),
         frameless=True,easy_drag=False,js_api=api,background_color="#101a24")
    api._bind(w)
    webview.start(gui="edgechromium",private_mode=False,storage_path=str(profile))
    return 0
if __name__=="__main__":raise SystemExit(main())
