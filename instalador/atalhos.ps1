# (12/11, Douglas) Atalhos de programa do CIS: abre com pythonw (sem janela preta), com o nome e o icone do CIS.
# Cria na Area de Trabalho, no menu Iniciar e dentro da pasta do programa. Uso: atalhos.ps1 -Py <python.exe do CIS>
param([string]$Py)
$raiz = Split-Path -Parent $PSScriptRoot
$nome = 'CIS - Clone Imagem Site'
$pyw = if ($Py) { Join-Path (Split-Path $Py) 'pythonw.exe' } else { '' }
if ($pyw -and (Test-Path $pyw)) { $alvo = $pyw; $arg = '"' + (Join-Path $raiz 'cis.py') + '"' } else { $alvo = Join-Path $raiz 'INICIAR.bat'; $arg = '' }
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) $nome
New-Item $menu -ItemType Directory -Force | Out-Null
$w = New-Object -ComObject WScript.Shell
foreach ($d in @([Environment]::GetFolderPath('Desktop'), $menu, $raiz)) {
  $s = $w.CreateShortcut((Join-Path $d ($nome + '.lnk')))
  $s.TargetPath = $alvo; $s.Arguments = $arg; $s.WorkingDirectory = $raiz
  $s.IconLocation = (Join-Path $raiz 'web\cis.ico'); $s.Description = $nome; $s.Save()
}
Write-Output ("atalhos -> " + $alvo)
