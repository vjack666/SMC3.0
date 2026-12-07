[CmdletBinding()]
param([switch]$Verify)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
foreach ($name in @('ict.py','server_lifecycle.py')) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $name) -PathType Leaf)) {
        throw "No se encontro el proyecto ICT 3.0: falta $name."
    }
}
$code = @(
    (Join-Path $env:LOCALAPPDATA 'Programs\Microsoft VS Code\Code.exe')
    (Join-Path $env:ProgramFiles 'Microsoft VS Code\Code.exe')
) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (-not $code) { throw 'No se encontro Visual Studio Code en Windows.' }

$desktop = [Environment]::GetFolderPath('DesktopDirectory')
if (-not $desktop -or -not (Test-Path -LiteralPath $desktop -PathType Container)) {
    throw 'No se encontro el Escritorio.'
}
$linkPath = Join-Path $desktop 'ICT 3.0 - Visual Studio Code.lnk'
$argsLine = '--new-window "{0}"' -f $root
$icon = Join-Path $root 'assets\ict3.ico'
if (-not (Test-Path -LiteralPath $icon -PathType Leaf)) { $icon = $code }
$shell = New-Object -ComObject WScript.Shell
$existing = Test-Path -LiteralPath $linkPath -PathType Leaf
$link = $shell.CreateShortcut($linkPath)
if ($existing -and ($link.TargetPath -ine $code -or $link.Arguments -cne $argsLine)) {
    throw 'Ya existe otro acceso directo con ese nombre. No se sobrescribio.'
}
if (-not $Verify) {
    $link.TargetPath = $code
    $link.Arguments = $argsLine
    $link.WorkingDirectory = $root
    $link.IconLocation = "$icon,0"
    $link.Description = 'Editar ICT 3.0 en Visual Studio Code sin iniciar el servidor'
    $link.Save()
}
if (-not (Test-Path -LiteralPath $linkPath -PathType Leaf)) { throw 'No se guardo el acceso directo.' }
$actual = $shell.CreateShortcut($linkPath)
if ($actual.TargetPath -ine $code -or $actual.Arguments -cne $argsLine -or $actual.WorkingDirectory -ine $root) {
    throw 'El acceso no apunta a la carpeta de ICT 3.0.'
}
Write-Output $linkPath
