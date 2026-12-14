$ErrorActionPreference = 'Stop'
$skin = Join-Path $PSScriptRoot 'TrustSkin-AI'
$python = $env:TRUSTSKIN_PYTHON
if (!$python) { $python = Join-Path $skin '.venv\Scripts\python.exe' }
if (!(Test-Path $python) -and !$env:TRUSTSKIN_PYTHON) {
    $python = Join-Path $PSScriptRoot '..\IPD(HAM10000)\.venv\Scripts\python.exe'
}
$python = (Resolve-Path -LiteralPath $python).Path
$medi = (Resolve-Path "$PSScriptRoot\.venv\Scripts\python.exe").Path
if (!$env:TRUSTSKIN_SELECTION -or $env:TRUSTSKIN_SELECTION -eq 'improve_model_selection.json') {
    & $python "$PSScriptRoot\skin_service\skin_assets.py"
    if ($LASTEXITCODE) { throw 'ConvNeXt setup failed. See README.' }
}
$jobs = @()
Push-Location "$PSScriptRoot\frontend"
try {
    foreach ($service in @(@($skin,$python,8000),@($PSScriptRoot,$medi,8001))) {
        $dir,$exe,$port = $service
        $jobs += Start-Job -ArgumentList $dir,$exe,$port,"$PSScriptRoot\skin_service" -ScriptBlock {
            param($dir,$exe,$port,$adapter)
            Set-Location -LiteralPath $dir
            if ($port -eq 8000) {
                & $exe -m uvicorn skin_api:app --app-dir $adapter --host 127.0.0.1 --port $port
            } else {
                & $exe -m uvicorn backend.main:app --host 127.0.0.1 --port $port
            }
        }
    }
    foreach ($port in 8000,8001) {
        $ready = $false
        for ($i=0; $i -lt 90; $i++) {
            if ($jobs.State -contains 'Completed' -or $jobs.State -contains 'Failed') {
                Receive-Job -Job $jobs
                throw 'API startup failed'
            }
            try {
                $null = Invoke-RestMethod "http://127.0.0.1:$port/openapi.json" -TimeoutSec 2
                $ready = $true
                break
            } catch { Start-Sleep -Seconds 1 }
        }
        if (!$ready) { throw "API on port $port timed out" }
    }
    npm.cmd run dev
} finally {
    $jobs | Stop-Job
    $jobs | Remove-Job
    Pop-Location
}
