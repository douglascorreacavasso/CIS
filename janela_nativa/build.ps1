param([Parameter(Mandatory=$true)][string]$WebView2Lib,[string]$OutDir=$PSScriptRoot)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$src=Join-Path $PSScriptRoot 'CisWindow.cs'
$icon=Join-Path $root 'web\cis.ico'
$csc=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
New-Item -ItemType Directory -Path $OutDir -Force|Out-Null
foreach($name in @('Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll')){Copy-Item -LiteralPath (Join-Path $WebView2Lib $name) -Destination $OutDir -Force}
Copy-Item -LiteralPath (Join-Path $WebView2Lib 'runtimes\win-x64\native\WebView2Loader.dll') -Destination $OutDir -Force
& $csc /nologo /target:winexe /platform:x64 /optimize+ /out:"$OutDir\CIS-JANELA.exe" /win32icon:"$icon" /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:"$OutDir\Microsoft.Web.WebView2.Core.dll" /r:"$OutDir\Microsoft.Web.WebView2.WinForms.dll" "$src"
if($LASTEXITCODE){throw 'Build failed'}
Get-FileHash "$OutDir\CIS-JANELA.exe","$OutDir\Microsoft.Web.WebView2.Core.dll","$OutDir\Microsoft.Web.WebView2.WinForms.dll","$OutDir\WebView2Loader.dll"
