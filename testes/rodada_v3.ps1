# Rodada completa: reinicia o servidor, analisa/gera a imagem 12 (misto), inspeciona camadas, monta zoom, limpa aprendizado de teste.
$py = "C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe"
$raiz = "C:\Users\Douglas\Downloads\NERAEL_CLONE"
& "$raiz\testes\reiniciar_servidor.ps1" | Out-Null
Set-Location $raiz
& $py testes\testar_v3.py 2>&1 | Select-Object -Last 1
& $py testes\inspecionar_html.py
& $py testes\depurar_camadas.py | Select-String "simb px"
& $py testes\zoom_esferas.py | Select-Object -Last 1
$ap = Join-Path $raiz "aprendizado\exemplos.jsonl"
if (Test-Path $ap) { Remove-Item -LiteralPath $ap -Confirm:$false }
