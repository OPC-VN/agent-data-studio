# Bộ cài và doctor tự quyết cách xử lý kết quả; bộ phân giải chỉ đọc đường dẫn trạm.
function Resolve-OpcosAdsStation([string]$RepoRoot, [string]$Python) {
    $opcosRoot = ([string]$env:OPCOS_ROOT).Trim()
    $workspaces = ([string]$env:OPCOS_WORKSPACES).Trim()
    $stationEnv = ([string]$env:WS_AGENT_DATA_STUDIO).Trim()
    $localLink = Test-Path -LiteralPath (Join-Path $RepoRoot 'studio.local.json')
    # Không cấu hình trạm v2: caller dùng basic, tương ứng WS_STATION_UNSET của bộ phân giải.
    if (-not $opcosRoot -and -not $workspaces -and -not $stationEnv -and -not $localLink) { return }

    $resolver = Join-Path $RepoRoot 'scripts\station_resolve.py'
    if (-not (Test-Path -LiteralPath $resolver -PathType Leaf)) { throw "Station resolver not found: $resolver" }
    if (-not $Python) {
        $Python = (Get-Command -Name python, py, python3 -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -First 1).Source
    }
    if (-not $Python) { throw 'Python is unavailable for the OpcOS station resolver.' }

    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $Python
    $start.Arguments = '-X utf8 -B "{0}" root' -f $resolver
    $start.EnvironmentVariables['PYTHONIOENCODING'] = 'utf-8'
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.StandardOutputEncoding = [Text.Encoding]::UTF8
    $start.StandardErrorEncoding = [Text.Encoding]::UTF8
    $process = [Diagnostics.Process]::Start($start)
    try {
        $clock = [Diagnostics.Stopwatch]::StartNew()
        $readOutput = $process.StandardOutput.ReadToEndAsync()
        $readError = $process.StandardError.ReadToEndAsync()
        if (-not $process.WaitForExit(40000)) {
            $process.Kill()
            throw 'The OpcOS station resolver timed out after 40 seconds.'
        }
        $remaining = [Math]::Max(0, 40000 - $clock.ElapsedMilliseconds)
        if (-not [Threading.Tasks.Task]::WaitAll(@($readOutput, $readError), [int]$remaining)) {
            throw 'Timed out reading the OpcOS station resolver output.'
        }
        $station = $readOutput.GetAwaiter().GetResult() -replace '\r?\n\z', ''
        $stderr = $readError.GetAwaiter().GetResult()
        $exitCode = $process.ExitCode
    } finally { $process.Dispose() }

    if ($exitCode -ne 0) {
        return [pscustomobject]@{ Path = $null; ExitCode = $exitCode; Stderr = $stderr }
    }
    $absolute = if ([IO.Path]::DirectorySeparatorChar -eq '\') {
        $station -match '^(?:[A-Za-z]:[\\/]|[\\/]{2}[^\\/]+[\\/][^\\/]+)'
    } else { [IO.Path]::IsPathRooted($station) }
    if (-not $absolute -or $station -match '[\x00\r\n]') {
        throw 'The OpcOS station resolver must print one absolute path.'
    }
    return [pscustomobject]@{ Path = $station; ExitCode = 0; Stderr = $stderr }
}
