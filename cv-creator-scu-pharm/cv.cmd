@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "cvhome=%USERPROFILE%\.local\share\cv-creator-scu-pharm"
set "base=%cvhome%\portable\Windows-x86_64"
set "managed=%base%\cpython-3.12.16"
set "py=%cvhome%\venv\Scripts\python.exe"
if exist "%py%" goto run
set "py=%managed%\python.exe"
if exist "%py%" goto run
set "py=%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
if exist "%py%" goto run
if /I not "%PROCESSOR_ARCHITECTURE%"=="AMD64" exit /b 2
set "tmpcv=%base%\download-%RANDOM%-%RANDOM%"
mkdir "%tmpcv%" || exit /b 1
set "archive=%tmpcv%\python.tar.gz"
curl.exe -q -fsSL --proto "=https" --retry 2 --connect-timeout 20 --max-time 600 -o "%archive%" "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.12.16%%2B20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz" || exit /b 1
powershell.exe -NoProfile -NonInteractive -Command "if ((Get-FileHash -LiteralPath $env:archive -Algorithm SHA256 -ErrorAction Stop).Hash -ne '51ce1061f62891598a63d3adefd55d4e6381ac82f2d2dbc7fe352511789831da') {throw 'Invalid SHA-256'}" || exit /b 1
tar.exe -xzf "%archive%" -C "%tmpcv%" || exit /b 1
move "%tmpcv%\python" "%managed%" >nul || exit /b 1
del "%archive%"
rmdir "%tmpcv%"
set "py=%managed%\python.exe"
:run
"%py%" -E -s -B "%~dp0scripts\bootstrap.py" %*
exit /b %errorlevel%
