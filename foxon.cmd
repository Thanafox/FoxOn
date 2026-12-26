@echo off
setlocal
set "pyexe=python"
if exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" set "pyexe=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "pyexe=%~dp0.venv\Scripts\python.exe"
if defined FOXON_PYTHON set "pyexe=%FOXON_PYTHON%"
"%pyexe%" -X utf8 "%~dp0foxon.py" %*
exit /b %errorlevel%
