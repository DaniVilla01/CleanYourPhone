# CleanYourPhone One-Liner Installer/Runner (Windows PowerShell)
# Usage (one-liner, default CLI):
#   irm https://raw.githubusercontent.com/DaniVilla01/CleanYourPhone/main/run.ps1 | iex
#
# Options via environment variables (work with the one-liner):
#   $env:CYP_DASHBOARD='1'; irm ... | iex   # start the web dashboard
#   $env:CYP_DRY_RUN='1';   irm ... | iex   # preview changes only
#   $env:CYP_RESTORE='1';   irm ... | iex   # restore packages disabled by the tool
#   $env:CYP_SKIP_DEPS='1'; irm ... | iex   # skip pip install
#
# Or download the file and use PowerShell switches:
#   powershell -ExecutionPolicy Bypass -File run.ps1 -Dashboard
#   powershell -ExecutionPolicy Bypass -File run.ps1 -DryRun
#   powershell -ExecutionPolicy Bypass -File run.ps1 -Restore
Param(
    [switch]$Dashboard,   # Start the web dashboard instead of the CLI
    [switch]$DryRun,      # CLI: preview changes without touching the device
    [switch]$Restore,     # CLI: re-enable packages disabled by the tool
    [switch]$SkipDeps     # Do not install Python dependencies
)

$ErrorActionPreference = 'Stop'

if ($env:CYP_DASHBOARD -eq '1') { $Dashboard = $true }
if ($env:CYP_DRY_RUN -eq '1')   { $DryRun = $true }
if ($env:CYP_RESTORE -eq '1')   { $Restore = $true }
if ($env:CYP_SKIP_DEPS -eq '1') { $SkipDeps = $true }

$RepoUrl    = 'https://github.com/DaniVilla01/CleanYourPhone.git'
$BackupDir  = if ($env:CYP_BACKUP_DIR) { $env:CYP_BACKUP_DIR } else { Join-Path $HOME '.cleanyourphone\backups' }
$TmpDir     = Join-Path ([System.IO.Path]::GetTempPath()) ("cyp-" + [guid]::NewGuid().ToString('N'))

function Fail([string]$Message) {
    Write-Host "X $Message" -ForegroundColor Red
    exit 1
}

function Require-Command([string]$Name, [string]$Hint) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        Fail "$Name no esta instalado. $Hint"
    }
}

Write-Host "Starting CleanYourPhone One-Liner (Windows)..." -ForegroundColor Cyan

# 1. Prerequisites
Require-Command 'git'  'Instala Git for Windows: https://git-scm.com/download/win'
Require-Command 'adb'  'Instala Android platform-tools y anade adb al PATH: https://developer.android.com/tools/releases/platform-tools'

$Python = $null
foreach ($candidate in @('python', 'py')) {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        try {
            $ver = & $candidate -c "import sys; print(sys.version_info[0], sys.version_info[1])" 2>$null
            $parts = "$ver".Trim().Split(' ')
            if ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 8) {
                $Python = $candidate
                break
            }
        } catch { }
    }
}
if (-not $Python) {
    Fail "Python 3.8+ no esta instalado. Descargalo en https://www.python.org/downloads/ (marca 'Add python.exe to PATH')."
}

try {
    # 2. Download the project into a temporary directory
    Write-Host "Descargando el proyecto desde GitHub..."
    New-Item -ItemType Directory -Path $TmpDir -Force | Out-Null
    & git clone --depth 1 $RepoUrl $TmpDir
    if ($LASTEXITCODE -ne 0) { Fail "No se pudo descargar el repositorio. Comprueba tu conexion." }
    Set-Location $TmpDir

    # 3. Isolated virtual environment
    Write-Host "Creando entorno virtual..."
    & $Python -m venv .venv
    if ($LASTEXITCODE -ne 0) { Fail "No se pudo crear el entorno virtual con $Python -m venv." }

    $VenvPython = Join-Path $TmpDir '.venv\Scripts\python.exe'
    $VenvPip    = Join-Path $TmpDir '.venv\Scripts\pip.exe'
    if (-not (Test-Path $VenvPython)) { Fail "Entorno virtual incompleto: no se encontro $VenvPython" }

    if (-not $SkipDeps) {
        Write-Host "Instalando dependencias..."
        & $VenvPip install -r requirements.txt --quiet
        if ($LASTEXITCODE -ne 0) { Fail "Fallo al instalar las dependencias (requirements.txt)." }
    }

    # 4. Verify the device is reachable before doing anything
    Write-Host "Verificando conexion con el dispositivo..."
    $devices = & adb devices 2>$null
    if (-not ($devices | Select-String -Pattern "\tdevice$")) {
        Fail "No se detecto ningun dispositivo autorizado. Activa la Depuracion USB y acepta la huella ADB en el movil."
    }

    if ($Dashboard) {
        Write-Host "Arrancando el dashboard en http://127.0.0.1:8000 ..." -ForegroundColor Green
        Write-Host "(Pulsa Ctrl+C para detenerlo. Los respaldos quedan en $BackupDir)"
        & $VenvPython main.py
        exit $LASTEXITCODE
    }

    # Keep backups OUTSIDE the temporary directory so they survive cleanup.
    New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null
    $env:CYP_BACKUP_DIR = $BackupDir

    $scriptArgs = @('execute_clean.py')
    if ($Restore) { $scriptArgs += '--restore' }
    elseif ($DryRun) { $scriptArgs += '--dry-run' }

    & $VenvPython @scriptArgs
    $exitCode = $LASTEXITCODE

    if ($exitCode -eq 0 -and -not $DryRun -and -not $Restore) {
        Write-Host "Proceso completado. Ya puedes desconectar el dispositivo." -ForegroundColor Green
        Write-Host "Respaldo guardado en: $BackupDir\system_backup.json"
        Write-Host "Para restaurar: vuelve a ejecutar este instalador con -Restore"
    }
    exit $exitCode
}
finally {
    Set-Location $HOME
    if (Test-Path $TmpDir) {
        Remove-Item -Recurse -Force $TmpDir -ErrorAction SilentlyContinue
    }
}
