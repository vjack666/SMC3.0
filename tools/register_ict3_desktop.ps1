[CmdletBinding()]
param([switch]$Verify)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $root '.venv\Scripts\pythonw.exe'
$launcher = Join-Path $PSScriptRoot 'ict3_open_app.py'
$icon = Join-Path $root 'assets\ict3.ico'
foreach ($required in @($python, $launcher, $icon)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Falta un componente del acceso directo. $required"
    }
}

$desktop = [Environment]::GetFolderPath([Environment+SpecialFolder]::DesktopDirectory)
if (-not $desktop -or -not (Test-Path -LiteralPath $desktop -PathType Container)) {
    throw 'El escritorio de la cuenta actual no está disponible.'
}
$name = "ICT 3.0 $([char]0x2014) Abrir aplicación.lnk"
$shortcutPath = Join-Path $desktop $name
$arguments = '"' + $launcher + '"'
$shell = New-Object -ComObject WScript.Shell
if (-not $Verify) {
    $shortcut = $shell.CreateShortcut($shortcutPath)
    if ((Test-Path -LiteralPath $shortcutPath -PathType Leaf) -and
        ($shortcut.TargetPath -ne $python -or $shortcut.Arguments -ne $arguments)) {
        throw "Ya existe otro acceso directo con este nombre. $shortcutPath"
    }
    $shortcut.TargetPath = $python
    $shortcut.Arguments = $arguments
    $shortcut.WorkingDirectory = $root
    $shortcut.IconLocation = "$icon,0"
    $shortcut.Description = 'Abrir el panel de ICT 3.0 con su servidor supervisado'
    $shortcut.Save()
}

if (-not (Test-Path -LiteralPath $shortcutPath -PathType Leaf)) {
    throw "Falta el acceso directo. $shortcutPath"
}
$stored = $shell.CreateShortcut($shortcutPath)
if ($stored.TargetPath -ne $python -or $stored.Arguments -ne $arguments -or
    $stored.WorkingDirectory -ne $root -or $stored.IconLocation -ne "$icon,0") {
    throw "El acceso directo no coincide con la configuración esperada. $shortcutPath"
}
Write-Output $shortcutPath
