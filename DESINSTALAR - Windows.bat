@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Tira os atalhos e o ambiente .venv do CIS. Os seus projetos e sites (pasta saidas) NAO sao apagados.
pause
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalador\instalar_windows.ps1" -Desinstalar
pause
