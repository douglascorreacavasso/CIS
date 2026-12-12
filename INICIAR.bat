@echo off
chcp 65001 >nul
title CIS - Clone Imagem Site
cd /d "%~dp0"
rem (12/11) Python: o ambiente proprio do CIS (criado pelo "INSTALAR - Windows.bat"); senao o que ja era usado; senao o do sistema
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe"
if not exist "%PY%" (where py >nul 2>&1 && (set "PY=py") || set "PY=python")
"%PY%" -c "import sys" >nul 2>&1
if errorlevel 1 (
  echo Python nao encontrado. Rodando o instalador...
  call "%~dp0INSTALAR - Windows.bat"
  exit /b
)
rem (11/11) atalho "CIS" na Area de Trabalho com o icone do CIS (so cria uma vez)
rem (12/11) este .bat agora e so reserva: o atalho certo abre com pythonw (sem janela preta) e e criado pelo instalador
if not exist "%USERPROFILE%\Desktop\CIS - Clone Imagem Site.lnk" powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\CIS - Clone Imagem Site.lnk');$s.TargetPath='%~dp0INICIAR.bat';$s.WorkingDirectory='%~dp0';$s.IconLocation='%~dp0web\cis.ico';$s.Save()" >nul 2>&1
rem (12/11) troca o atalho antigo (abria este .bat com janela preta) pelo novo: pythonw + cis.py, icone e nome do CIS,
rem na Area de Trabalho, no menu Iniciar e na pasta do programa (so uma vez)
set "PYW=%PY:python.exe=pythonw.exe%"
if exist "%PYW%" if not exist "%~dp0config\atalho_v2.ok" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalador\atalhos.ps1" -Py "%PY%" >nul 2>&1
  if not exist "%~dp0config" mkdir "%~dp0config"
  echo ok> "%~dp0config\atalho_v2.ok"
)
echo Abrindo CIS - Clone Imagem Site em http://127.0.0.1:8765 ...
rem cis.py abre o servidor e a janela propria do CIS (Edge/Chrome como aplicativo); na 1a vez confere e instala o que faltar
"%PY%" cis.py
rem (12/11) fechou a janela do CIS = o servidor sai e esta janela fecha junto; so espera se deu erro
if errorlevel 1 pause
