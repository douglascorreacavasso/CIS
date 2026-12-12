param([string]$img, [string]$esferas)
$py = "C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe"
$o = "C:\Users\Douglas\Downloads\NERAEL_CLONE\testes\esferas_svg"
& $py "C:\Users\Douglas\Downloads\NERAEL_CLONE\testes\testar_esfera_svg.py" $img $esferas.Split(' ')
Remove-Item "$o\print.png" -ErrorAction SilentlyContinue
& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless=new --disable-gpu --hide-scrollbars "--user-data-dir=$env:TEMP\edge_perfil_revisao_imagem_site" --window-size=900,1300 "--screenshot=$o\print.png" "file:///$($o -replace '\\','/')/teste.html" 2>$null
Start-Sleep 1
