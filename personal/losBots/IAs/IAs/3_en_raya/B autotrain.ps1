$IAName = Split-Path -Leaf $PSScriptRoot
$FileName = [System.IO.Path]::GetFileNameWithoutExtension($MyInvocation.MyCommand.Name)

$Root = [System.IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot "..\..")
)

$PythonFolder = Join-Path $Root "Python"
$PythonScript = Join-Path $PythonFolder "$IAName\$FileName.py"
$LibraryFolder = Join-Path $PythonFolder "Python"

if (-not (Test-Path -LiteralPath $PythonScript -PathType Leaf)) {
    Read-Host "No se encuentra el archivo Python. ENTER para cerrar"
    exit 1
}

if (-not (Test-Path -LiteralPath (Join-Path $LibraryFolder "ialab\__init__.py") -PathType Leaf)) {
    Read-Host "No se encuentra ialab. ENTER para cerrar"
    exit 1
}

$env:PYTHONPATH = $LibraryFolder

$Arguments = Read-Host "Argumentos para Python"

if ([string]::IsNullOrWhiteSpace($Arguments)) {
    python $PythonScript
}

exit $LASTEXITCODE