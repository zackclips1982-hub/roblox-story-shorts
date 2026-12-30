# Windows installer: gets uv and a private Python, then setup.py does the rest. Extra arguments go to setup.py.
$ErrorActionPreference = 'Stop'
$data = if ($env:RSS_DATA) { $env:RSS_DATA } else { Join-Path $env:USERPROFILE '.roblox-story-shorts' }
function Update-SessionPath { $env:PATH = (@("$env:USERPROFILE\.local\bin", $env:PATH, [Environment]::GetEnvironmentVariable('PATH', 'User'), [Environment]::GetEnvironmentVariable('PATH', 'Machine')) -join ';') }
Update-SessionPath
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host 'Installing uv (Python manager)'
  if (Get-Command winget -ErrorAction SilentlyContinue) { winget install --id astral-sh.uv -e --silent --accept-package-agreements --accept-source-agreements | Out-Null; Update-SessionPath }
  if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { powershell -NoProfile -ExecutionPolicy Bypass -Command 'irm https://astral.sh/uv/install.ps1 | iex'; Update-SessionPath }
  if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { Write-Host 'INSTALL FAILED: uv could not be installed. See https://docs.astral.sh/uv/'; exit 1 }
}
$env:UV_LINK_MODE = 'copy'; $env:PYTHONUTF8 = '1'
$ErrorActionPreference = 'Continue'
$py = "$data\env\Scripts\python.exe"
$works = $false; if (Test-Path $py) { & $py -c 'pass'; $works = $LASTEXITCODE -eq 0 }
if (-not $works) { uv venv --clear --managed-python --python 3.12 "$data\env"; if ($LASTEXITCODE) { Write-Host 'INSTALL FAILED: Python environment'; exit 1 } }
& $py "$PSScriptRoot\setup.py" @args
exit $LASTEXITCODE
