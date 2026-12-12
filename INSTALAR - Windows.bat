@echo off
chcp 65001 >nul
title Instalar CIS - Clone Imagem Site
cd /d "%~dp0"
echo Instalando o CIS - Clone Imagem Site (Windows 8, 8.1, 10 e 11)...
echo Ele confere e instala sozinho o que faltar: Python, bibliotecas, Tesseract e atalhos.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalador\instalar_windows.ps1" %*
pause
