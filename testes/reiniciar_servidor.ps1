# Para SÓ o servidor deste programa (porta 8765, linha de comando servidor.py) e sobe de novo, escondido.
$p = (Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue).OwningProcess
if ($p) {
  $c = (Get-CimInstance Win32_Process -Filter "ProcessId=$p").CommandLine
  if ($c -match 'servidor\.py') { Stop-Process -Id $p -Confirm:$false; Start-Sleep 1 }
}
Start-Process -FilePath "C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe" -ArgumentList "servidor.py" -WorkingDirectory "C:\Users\Douglas\Downloads\NERAEL_CLONE" -WindowStyle Hidden
Start-Sleep 2
(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue).OwningProcess
