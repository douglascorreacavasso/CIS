$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
$sites = Join-Path (Split-Path -Parent $raiz) 'CIS - SITES GERADOS'

$proibidos = Get-ChildItem -LiteralPath $raiz -Recurse -Force -ErrorAction SilentlyContinue |
    Where-Object {
        $_.Name -eq '__pycache__' -or
        $_.Name -eq '.venv' -or
        $_.Name -like '_backup*' -or
        $_.Name -like '*.antes*'
    }

$indices = if (Test-Path -LiteralPath $sites) {
    @(Get-ChildItem -LiteralPath $sites -Recurse -Force -File -Filter 'index.html' -ErrorAction SilentlyContinue).Count
} else { 0 }

[pscustomobject]@{
    Raiz = $raiz
    ItensProibidos = @($proibidos).Count
    PastaSitesExiste = Test-Path -LiteralPath $sites
    SitesComIndex = $indices
}

if ($proibidos) {
    $proibidos | Select-Object -ExpandProperty FullName
    exit 1
}

