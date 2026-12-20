param([Parameter(Mandatory)][string]$ProjectRoot,[switch]$Preview)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path
$argsForPython = @((Join-Path $PSScriptRoot 'Apply-Rivora.py'), '--project-root', $root)
if ($Preview) { $argsForPython += '--preview' }
$python = Join-Path $root '.venv/Scripts/python.exe'
if (Test-Path -LiteralPath $python) {
    & $python @argsForPython
} elseif (Get-Command py.exe -ErrorAction SilentlyContinue) {
    & py.exe -3.12 @argsForPython
} else {
    & python @argsForPython
}
exit $LASTEXITCODE
