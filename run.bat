@echo off
rem CleanYourPhone One-Liner Installer/Runner (Windows CMD wrapper)
rem Usage:
rem   curl -sSL -o run.bat https://raw.githubusercontent.com/DaniVilla01/CleanYourPhone/main/run.bat && run.bat
rem
rem Arguments are forwarded to run.ps1:
rem   run.bat -Dashboard   Start the web dashboard
rem   run.bat -DryRun      Preview changes without touching the device
rem   run.bat -Restore     Re-enable packages disabled by the tool
rem   run.bat -SkipDeps    Skip dependency installation
setlocal

set "PS1_URL=https://raw.githubusercontent.com/DaniVilla01/CleanYourPhone/main/run.ps1"
set "PS1_FILE=%TEMP%\cleanyourphone-run-%RANDOM%.ps1"

where powershell >nul 2>&1
if errorlevel 1 (
    echo X PowerShell no esta disponible en este sistema.
    echo   Instala PowerShell o ejecuta el proyecto manualmente con Python.
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri '%PS1_URL%' -OutFile '%PS1_FILE%'"
if errorlevel 1 (
    echo X No se pudo descargar run.ps1 desde %PS1_URL%
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1_FILE%" %*
set "RC=%ERRORLEVEL%"

del /q "%PS1_FILE%" >nul 2>&1
endlocal & exit /b %RC%
