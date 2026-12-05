# Bộ cài và doctor tự quyết cách xử lý kết quả; bộ phân giải chỉ đọc đường dẫn trạm.
function Resolve-OpcosAdsStation([string]$RepoRoot, [string]$Python) {
    $opcosRoot = ([string]$env:OPCOS_ROOT).Trim()
    $workspaces = ([string]$env:OPCOS_WORKSPACES).Trim()
    if (-not $opcosRoot -and -not $workspaces) { return }

    if (-not $opcosRoot) { $opcosRoot = Split-Path -Parent $workspaces.TrimEnd('\', '/') }
    if (-not $opcosRoot) { throw 'Cannot determine the OpcOS root from OPCOS_WORKSPACES.' }
    $resolver = Join-Path $opcosRoot 'system\operations\lib\ws_resolve.py'
    if (-not (Test-Path -LiteralPath $resolver -PathType Leaf)) { throw "OpcOS station resolver not found: $resolver" }
    if (-not $Python) {
        $Python = (Get-Command -Name python, py, python3 -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -First 1).Source
    }
    if (-not $Python) { throw 'Python is unavailable for the OpcOS station resolver.' }

    $manifest = Join-Path $RepoRoot 'workspace.station.json'
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $Python
    $start.Arguments = '-X utf8 -B "{0}" station agent-data-studio --manifest "{1}"' -f $resolver, $manifest
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.StandardOutputEncoding = [Text.Encoding]::UTF8
    $start.StandardErrorEncoding = [Text.Encoding]::UTF8
    $process = [Diagnostics.Process]::Start($start)
    try {
        $readError = $process.StandardError.ReadToEndAsync()
        $station = $process.StandardOutput.ReadToEnd().TrimEnd("`r", "`n")
        $stderr = $readError.GetAwaiter().GetResult()
        $process.WaitForExit()
        $exitCode = $process.ExitCode
    } finally { $process.Dispose() }

    if ($exitCode -ne 0) {
        return [pscustomobject]@{ Path = $null; ExitCode = $exitCode; Stderr = $stderr }
    }
    if (-not [IO.Path]::IsPathRooted($station) -or $station -match '[\r\n]') {
        throw 'The OpcOS station resolver must print one absolute path.'
    }
    return [pscustomobject]@{ Path = $station; ExitCode = 0; Stderr = $stderr }
}
