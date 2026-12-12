#!/usr/bin/env bash
# CIS - Clone Imagem Site: instalador para Mac e Linux (12/11, Douglas)
# Confere e instala TUDO que faltar: Python 3, bibliotecas (numpy, OpenCV, scipy), Tesseract com portugues, navegador
# e cria o atalho (Mac: CIS.app em ~/Applications; Linux: menu de aplicativos e Area de Trabalho).
# Uso:  bash instalador/instalar_unix.sh            (ou --desinstalar: tira atalhos e o .venv; os projetos ficam)
set -u
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"
SO="$(uname -s)"
VENV="$RAIZ/.venv"
NOME="CIS - Clone Imagem Site"
passo(){ printf '\n\033[36m== %s\033[0m\n' "$1"; }
diga(){ printf '%s\n' "$1"; }
SUDO=""; if [ "$(id -u)" != "0" ] && command -v sudo >/dev/null 2>&1; then SUDO="sudo"; fi

if [ "${1:-}" = "--desinstalar" ]; then
  passo "Tirando atalhos e o .venv (a pasta saidas com os seus projetos NAO e apagada)"
  rm -rf "$HOME/Applications/CIS.app" "$HOME/.local/share/applications/cis-clone-imagem-site.desktop" "$HOME/Desktop/cis-clone-imagem-site.desktop" "$HOME/Área de Trabalho/cis-clone-imagem-site.desktop" "$VENV"
  diga "Pronto."; exit 0
fi

diga "CIS - instalador | $SO $(uname -m) | pasta: $RAIZ"

# ------------------------------------------------------------ 1. Python 3.8+
passo "1/5  Python"
achar_py(){ for c in "$VENV/bin/python" python3.13 python3.12 python3.11 python3.10 python3.9 python3.8 python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
    if command -v "$c" >/dev/null 2>&1 || [ -x "$c" ]; then
      if "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)' >/dev/null 2>&1; then echo "$c"; return 0; fi
    fi; done; return 1; }
PY="$(achar_py || true)"
if [ -z "$PY" ]; then
  diga "Python 3.8+ nao encontrado. Instalando..."
  if [ "$SO" = "Darwin" ]; then
    if ! command -v brew >/dev/null 2>&1 && [ ! -x /opt/homebrew/bin/brew ] && [ ! -x /usr/local/bin/brew ]; then
      diga "Instalando o Homebrew (gerenciador de programas do Mac)..."
      NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    fi
    for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)"; done
    brew install python@3.12
  elif command -v apt-get >/dev/null; then $SUDO apt-get update -y && $SUDO apt-get install -y python3 python3-venv python3-pip
  elif command -v dnf >/dev/null; then $SUDO dnf install -y python3 python3-pip
  elif command -v yum >/dev/null; then $SUDO yum install -y python3 python3-pip
  elif command -v pacman >/dev/null; then $SUDO pacman -S --noconfirm --needed python python-pip
  elif command -v zypper >/dev/null; then $SUDO zypper --non-interactive install python3 python3-pip
  fi
  PY="$(achar_py || true)"
fi
[ -z "$PY" ] && { diga "Nao consegui instalar o Python 3. Instale pelo gerenciador do sistema e rode de novo."; exit 1; }
diga "Python: $PY ($("$PY" -V 2>&1))"

# ------------------------------------------------------------ 2. ambiente proprio (.venv) + bibliotecas
passo "2/5  Ambiente do CIS e bibliotecas (numpy, OpenCV, scipy)"
if [ ! -x "$VENV/bin/python" ]; then
  "$PY" -m venv "$VENV" 2>/dev/null || {
    # Debian/Ubuntu: o venv vem num pacote separado
    command -v apt-get >/dev/null && $SUDO apt-get install -y python3-venv && "$PY" -m venv "$VENV"; }
fi
VPY="$VENV/bin/python"; [ -x "$VPY" ] || VPY="$PY"
"$VPY" -m pip install --upgrade pip --disable-pip-version-check -q
"$VPY" -m pip install -r "$RAIZ/requirements.txt" --disable-pip-version-check

# ------------------------------------------------------------ 3. Tesseract, navegador, bibliotecas do sistema e teste
passo "3/5  Tesseract (OCR), navegador e teste do CIS"
"$VPY" "$RAIZ/verificar.py" --auto; PRONTO=$?

# ------------------------------------------------------------ 4. atalhos
passo "4/5  Atalho"
chmod +x "$RAIZ/INICIAR - Mac.command" "$RAIZ/iniciar.sh" 2>/dev/null
if [ "$SO" = "Darwin" ]; then
  APP="$HOME/Applications/CIS.app"; mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
  cat > "$APP/Contents/MacOS/CIS" <<EOS
#!/bin/bash
cd "$RAIZ" && exec "$VPY" cis.py
EOS
  chmod +x "$APP/Contents/MacOS/CIS"
  cp "$RAIZ/web/cis.png" "$APP/Contents/Resources/cis.png" 2>/dev/null
  if command -v sips >/dev/null && command -v iconutil >/dev/null; then
    IS="$(mktemp -d)/cis.iconset"; mkdir -p "$IS"
    for t in 16 32 64 128 256 512; do sips -z $t $t "$RAIZ/web/cis.png" --out "$IS/icon_${t}x${t}.png" >/dev/null 2>&1; done
    iconutil -c icns "$IS" -o "$APP/Contents/Resources/cis.icns" 2>/dev/null
  fi
  cat > "$APP/Contents/Info.plist" <<EOS
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>CFBundleName</key><string>CIS</string><key>CFBundleDisplayName</key><string>$NOME</string>
<key>CFBundleExecutable</key><string>CIS</string><key>CFBundleIdentifier</key><string>local.cis.cloneimagemsite</string>
<key>CFBundleIconFile</key><string>cis.icns</string><key>CFBundlePackageType</key><string>APPL</string><key>LSMinimumSystemVersion</key><string>10.13</string></dict></plist>
EOS
  xattr -dr com.apple.quarantine "$APP" "$RAIZ" 2>/dev/null
  diga "Criado: ~/Applications/CIS.app (pode arrastar para o Dock)."
else
  D="$HOME/.local/share/applications"; mkdir -p "$D"
  cat > "$D/cis-clone-imagem-site.desktop" <<EOS
[Desktop Entry]
Type=Application
Name=$NOME
Comment=Converte imagens e sites em sites editaveis
Exec="$VPY" "$RAIZ/cis.py"
Path=$RAIZ
Icon=$RAIZ/web/cis.png
Terminal=true
Categories=Graphics;Development;
EOS
  chmod +x "$D/cis-clone-imagem-site.desktop"
  for DT in "$HOME/Desktop" "$HOME/Área de Trabalho" "$(command -v xdg-user-dir >/dev/null && xdg-user-dir DESKTOP 2>/dev/null)"; do
    if [ -n "$DT" ] && [ -d "$DT" ]; then cp "$D/cis-clone-imagem-site.desktop" "$DT/"; chmod +x "$DT/cis-clone-imagem-site.desktop"; gio set "$DT/cis-clone-imagem-site.desktop" metadata::trusted true 2>/dev/null; break; fi
  done
  diga "Criado: atalho no menu de aplicativos (e na Area de Trabalho)."
fi

# ------------------------------------------------------------ 5. fim
passo "5/5  Pronto"
[ "$PRONTO" = "0" ] && diga "Tudo instalado e conferido." || diga "Instalado, mas o verificador apontou algo (veja acima e verificacao.json)."
if [ -t 0 ]; then read -r -p "Abrir o CIS agora? [S/n] " R; case "${R:-s}" in [sSyY]*) exec "$VPY" "$RAIZ/cis.py";; esac; fi
