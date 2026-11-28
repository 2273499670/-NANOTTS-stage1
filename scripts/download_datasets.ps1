param(
    [string]$DataDir = "C:\Users\61522\RiderProjects\NANO_TTS\data\raw",
    [string]$Url = "https://www.openslr.org/resources/93/data_aishell3.tgz",
    [long]$ExpectedSize = 19057141777
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
$log = Join-Path $DataDir "download.log"
$pkg = Join-Path $DataDir "data_aishell3.tgz"
$extractDir = Join-Path $DataDir "data_aishell3"

function Log($message) {
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$ts $message" | Tee-Object -FilePath $log -Append
}

Log "start. DataDir=$DataDir"

if (Test-Path $extractDir) {
    $found = Get-ChildItem $extractDir -Recurse -Filter content.txt -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) {
        Log "already extracted at $extractDir"
        Log "DONE"
        exit 0
    }
}

$needDownload = $true
if (Test-Path $pkg) {
    $current = (Get-Item $pkg).Length
    if ($current -eq $ExpectedSize) {
        Log "package already complete ($current bytes)"
        $needDownload = $false
    } else {
        Log "resuming from $current bytes"
    }
}

if ($needDownload) {
    Log "downloading $Url"
    & curl.exe -L --fail --retry 10 --retry-delay 5 --retry-all-errors -C - -o $pkg $Url
    if ($LASTEXITCODE -ne 0) {
        Log "curl failed with exit code $LASTEXITCODE"
        exit 1
    }
}

$size = (Get-Item $pkg).Length
Log "package size: $size"
if ($size -ne $ExpectedSize) {
    Log "size mismatch (expected $ExpectedSize); aborting extraction"
    exit 1
}

Log "extracting..."
& tar.exe -xzf $pkg -C $DataDir
if ($LASTEXITCODE -ne 0) {
    Log "tar failed with exit code $LASTEXITCODE"
    exit 1
}

Log "DONE"
