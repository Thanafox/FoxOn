@echo off
call "%~dp0foxon.cmd" run %*
if errorlevel 1 pause
