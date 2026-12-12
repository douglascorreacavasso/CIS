# CIS - Clone Imagem Site: instalador para Windows 8, 8.1, 10 e 11 (12/11, Douglas)
# Confere e instala TUDO que faltar: Python, bibliotecas (numpy, OpenCV, scipy), Tesseract (OCR) com portugues,
# navegador, e cria os atalhos (Area de Trabalho e menu Iniciar). Pode rodar de novo quantas vezes quiser.
# Uso: clique duas vezes em "INSTALAR - Windows.bat"  (ou: powershell -ExecutionPolicy Bypass -File instalar_windows.ps1 [-Desinstalar])
param([switch]$Desinstalar)
$ErrorActionPreference = 'Continue'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor 3072 } catch {}   # TLS 1.2 (Windows 8)
$raiz = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$venv = Join-Path $raiz '.venv'
$vpy = Join-Path $venv 'Scripts\python.exe'
$nome = 'CIS - Clone Imagem Site'
$desk = [Environment]::GetFolderPath('Desktop')
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) $nome
function Diga($t, $c = 'Gray') { Write-Host $t -ForegroundColor $c }
function Passo($t) { Write-Host ''; Write-Host ('== ' + $t) -ForegroundColor Cyan }

if ($Desinstalar) {
  Passo 'Tirando os atalhos e o ambiente do CIS (os seus projetos e sites em "saidas" NAO sao apagados)'
  Remove-Item (Join-Path $desk ($nome + '.lnk')) -ErrorAction SilentlyContinue
  Remove-Item $menu -Recurse -ErrorAction SilentlyContinue
  if (Test-Path $venv) { Remove-Item $venv -Recurse -Force -ErrorAction SilentlyContinue }
  Diga 'Pronto. Para usar de novo, rode o instalador.' Green
  exit 0
}

$v = [Environment]::OSVersion.Version
$win = if ($v.Major -ge 10) { if ($v.Build -ge 22000) { 'Windows 11' } else { 'Windows 10' } } elseif ($v.Minor -eq 3) { 'Windows 8.1' } elseif ($v.Minor -eq 2) { 'Windows 8' } else { 'Windows ' + $v }
$x64 = [Environment]::Is64BitOperatingSystem
Diga ('CIS - instalador  |  ' + $win + ' (' + $(if ($x64) { '64 bits' } else { '32 bits' }) + ')  |  pasta: ' + $raiz) Magenta
if ($v.Major -lt 6 -or ($v.Major -eq 6 -and $v.Minor -lt 2)) { Diga 'Este Windows e anterior ao 8: o CIS precisa do Windows 8 ou mais novo.' Red; exit 1 }

# ---------------------------------------------------------------- 1. Python
Passo '1/5  Python'
function TestaPy($cmd, $args0) {
  try {
    $o = & $cmd @args0 -c "import sys;print('%d.%d' % sys.version_info[:2]);print(sys.executable)" 2>$null
    if ($LASTEXITCODE -eq 0 -and $o) { $ver = [version]($o[0]); if ($ver -ge [version]'3.8') { return $o[1] } }
  } catch {}
  return $null
}
$py = $null
if (Test-Path $vpy) { $py = TestaPy $vpy @() }
if (-not $py) { $py = TestaPy 'py' @('-3') }
if (-not $py) { $py = TestaPy 'python' @() }
if (-not $py) {
  foreach ($d in @("$env:LOCALAPPDATA\Programs\Python", "$env:ProgramFiles", "${env:ProgramFiles(x86)}")) {
    if ($d -and (Test-Path $d)) { Get-ChildItem $d -Directory -Filter 'Python3*' -ErrorAction SilentlyContinue | Sort-Object Name -Descending | ForEach-Object {
      if (-not $py) { $c = Join-Path $_.FullName 'python.exe'; if (Test-Path $c) { $py = TestaPy $c @() } } } }
  }
}
if (-not $py) {
  # versao certa para cada Windows: 8 -> 3.8, 8.1 -> 3.11, 10/11 -> 3.12
  $pv = if ($v.Major -ge 10) { '3.12.8' } elseif ($v.Minor -eq 3) { '3.11.9' } else { '3.8.10' }
  Diga ('Python nao encontrado. Instalando o Python ' + $pv + ' (so para este usuario, sem pedir administrador)...') Yellow
  $ok = $false
  if ($v.Major -ge 10 -and (Get-Command winget -ErrorAction SilentlyContinue)) {
    $id = 'Python.Python.' + ($pv.Split('.')[0..1] -join '.')
    winget install -e --id $id --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
    $ok = ($LASTEXITCODE -eq 0)
  }
  if (-not $ok) {
    $arq = 'python-' + $pv + $(if ($x64) { '-amd64' } else { '' }) + '.exe'
    $url = 'https://www.python.org/ftp/python/' + $pv + '/' + $arq
    $dest = Join-Path $env:TEMP $arq
    Diga ('Baixando ' + $url)
    try { (New-Object Net.WebClient).DownloadFile($url, $dest) } catch { Diga ('Nao baixou: ' + $_) Red }
    if (Test-Path $dest) { Start-Process $dest -ArgumentList '/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_pip=1 Include_test=0' -Wait }
  }
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine')
  $py = TestaPy 'py' @('-3'); if (-not $py) { $py = TestaPy 'python' @() }
  if (-not $py) { $c = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python" -Recurse -Filter python.exe -ErrorAction SilentlyContinue | Select-Object -First 1; if ($c) { $py = TestaPy $c.FullName @() } }
}
if (-not $py) { Diga 'Nao consegui instalar o Python. Instale pelo site python.org (marque "Add to PATH") e rode este instalador de novo.' Red; Read-Host 'Enter para sair'; exit 1 }
Diga ('Python: ' + $py) Green

# ---------------------------------------------------------------- 2. ambiente proprio do CIS (.venv) + bibliotecas
Passo '2/5  Ambiente do CIS e bibliotecas (numpy, OpenCV, scipy)'
if (-not (Test-Path $vpy)) { & $py -m venv $venv | Out-Host }
if (-not (Test-Path $vpy)) { Diga 'Nao criei o .venv; uso o Python do sistema.' Yellow; $vpy = $py }
& $vpy -m pip install --upgrade pip --disable-pip-version-check -q | Out-Host
& $vpy -m pip install -r (Join-Path $raiz 'requirements.txt') --disable-pip-version-check | Out-Host

# ---------------------------------------------------------------- 3. Tesseract, navegador, teste (o verificador faz e conserta)
Passo '3/5  Tesseract (OCR), navegador e teste do CIS'
& $vpy (Join-Path $raiz 'verificar.py') --auto | Out-Host
$pronto = ($LASTEXITCODE -eq 0)

# ---------------------------------------------------------------- 4. atalhos
Passo '4/5  Atalhos (Area de Trabalho e menu Iniciar)'
# (12/11, Douglas) atalho de programa de verdade: abre com pythonw (SEM janela preta), nome e icone do CIS,
# na Area de Trabalho, no menu Iniciar e dentro da pasta do programa. O INICIAR.bat fica so como reserva.
$vpyw = Join-Path (Split-Path $vpy) 'pythonw.exe'
if (Test-Path $vpyw) { $alvo = $vpyw; $args_ = '"' + (Join-Path $raiz 'cis.py') + '"' } else { $alvo = Join-Path $raiz 'INICIAR.bat'; $args_ = '' }
$ico = Join-Path $raiz 'web\cis.ico'
function Atalho($lnk) { $s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk); $s.TargetPath = $alvo; $s.Arguments = $args_; $s.WorkingDirectory = $raiz; $s.IconLocation = $ico; $s.Description = 'CIS - Clone Imagem Site'; $s.WindowStyle = 7; $s.Save() }
try { Atalho (Join-Path $desk ($nome + '.lnk')); New-Item $menu -ItemType Directory -Force | Out-Null; Atalho (Join-Path $menu ($nome + '.lnk')); Atalho (Join-Path $raiz ($nome + '.lnk')); Diga 'Atalhos criados (Area de Trabalho, menu Iniciar e na pasta do programa).' Green } catch { Diga ('Atalhos: ' + $_) Yellow }

# ---------------------------------------------------------------- 5. fim
Passo '5/5  Pronto'
if ($pronto) { Diga 'Tudo instalado e conferido. Abra pelo atalho "CIS - Clone Imagem Site".' Green } else { Diga 'Instalado, mas o verificador apontou algo (veja acima e verificacao.json).' Yellow }
$r = Read-Host 'Abrir o CIS agora? [S/n]'
if ($r -eq '' -or $r -match '^[sSyY]') { if ($args_) { Start-Process $alvo -ArgumentList $args_ -WorkingDirectory $raiz } else { Start-Process $alvo -WorkingDirectory $raiz } }
