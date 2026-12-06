param(
    [string]$EngineSource = "C:\Users\$env:USERNAME\Desktop\MT5-POI-Compartido\SMC3.0\motor_smc\fuentes\ict2",
    [string]$BootstrapPython = "C:\Users\$env:USERNAME\Desktop\MT5-POI-Compartido\SMC3.0\.venv\Scripts\python.exe"
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

$engineRevision = "f453bf2a9d35997cec774048a7ead25237399ac9"
$engineTarget = Join-Path $root "motor_smc\fuentes\ict2"

if (-not (Test-Path $EngineSource)) { throw "ICT2 source clone not found: $EngineSource" }
if (-not (Test-Path $BootstrapPython)) { throw "Bootstrap Python not found: $BootstrapPython" }

$observed = (& git -C $EngineSource rev-parse HEAD).Trim()
if ($observed -ne $engineRevision) { throw "ICT2 revision mismatch: $observed" }

New-Item -ItemType Directory -Force -Path (Split-Path $engineTarget) | Out-Null
if (Test-Path $engineTarget) { Remove-Item -Recurse -Force $engineTarget }
Copy-Item -Recurse -Force $EngineSource $engineTarget
& git -C $engineTarget checkout --detach --force $engineRevision
& git -C $engineTarget clean -fd
& git -C $engineTarget reset --hard $engineRevision
$observedTarget = (& git -C $engineTarget rev-parse HEAD).Trim()
if ($observedTarget -ne $engineRevision) { throw "ICT2 isolated checkout mismatch: $observedTarget" }

Remove-Item -Recurse -Force (Join-Path $engineTarget ".git")
[System.IO.File]::WriteAllText((Join-Path $engineTarget "REVISION"), "$engineRevision`n", [System.Text.ASCIIEncoding]::new())
$entries = @()
Get-ChildItem -LiteralPath $engineTarget -Recurse -File |
    Where-Object { $_.FullName -notmatch '\\.git\\' -and $_.Name -ne 'integrity_manifest.json' -and $_.Extension -ne '.pyc' -and $_.FullName -notmatch '\\__pycache__\\' } |
    Sort-Object { $_.FullName.Substring($engineTarget.Length + 1).Replace('\','/') } |
    ForEach-Object {
        $relative = $_.FullName.Substring($engineTarget.Length + 1).Replace('\','/')
        $bytes = [System.IO.File]::ReadAllBytes($_.FullName)
        $text = [System.Text.Encoding]::UTF8.GetString($bytes)
        $text = $text.Replace("`r`n","`n").Replace("`r","`n")
        $normalized = [System.Text.Encoding]::UTF8.GetBytes($text)
        $sha = (Get-FileHash -Algorithm SHA256 -InputStream ([System.IO.MemoryStream]::new($normalized))).Hash.ToLower()
        $entries += [ordered]@{path=$relative; size_bytes=$normalized.Length; sha256=$sha}
    }
$manifest = [ordered]@{
    schema_version=1
    revision=$engineRevision
    hash_normalization="CRLF/CR to LF"
    files=$entries
}
$manifestPath = Join-Path $engineTarget "integrity_manifest.json"
$manifestJson = $manifest | ConvertTo-Json -Depth 4
[System.IO.File]::WriteAllText($manifestPath, $manifestJson + "`n", [System.Text.UTF8Encoding]::new($false))
$manifestText = [System.IO.File]::ReadAllText($manifestPath)
$manifestText = $manifestText.Replace("`r`n","`n").Replace("`r","`n")
$manifestNormalized = [System.Text.Encoding]::UTF8.GetBytes($manifestText)
$manifestHash = (Get-FileHash -Algorithm SHA256 -InputStream ([System.IO.MemoryStream]::new($manifestNormalized))).Hash.ToLower()
$manifestHash = $manifestHash.Trim()
$ictPath = Join-Path $root "ict.py"
$ictContent = Get-Content -Raw $ictPath
$ictContent = [regex]::Replace($ictContent, 'ENGINE_MANIFEST_SHA256 = "[0-9a-f]+"', "ENGINE_MANIFEST_SHA256 = `"$manifestHash`"")
[System.IO.File]::WriteAllText($ictPath, $ictContent, [System.Text.UTF8Encoding]::new($false))

$venv = Join-Path $root ".venv"
if (Test-Path $venv) { Remove-Item -Recurse -Force $venv }
& $BootstrapPython -m venv $venv
$python = Join-Path $venv "Scripts\python.exe"
& $python -m pip install --disable-pip-version-check -r (Join-Path $root "requirements.lock.txt")

$testRuntime = Join-Path $root ".ict3-m15-test-runtime"
@("data", "cache", "logs", "output") | ForEach-Object {
    New-Item -ItemType Directory -Force -Path (Join-Path $testRuntime $_) | Out-Null
}
Copy-Item (Join-Path (Split-Path $root) "SMC3.0\data\cuenta.json") (Join-Path $testRuntime "data\cuenta.json")

Write-Output "ICT2_REVISION=$observedTarget"
Write-Output "PYTHON_VERSION=$(& $python --version)"
Write-Output "ENGINE_PATH=$engineTarget"
Write-Output "TEST_RUNTIME=$testRuntime"
