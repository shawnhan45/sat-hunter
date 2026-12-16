@echo off
setlocal
cd /d "%~dp0"
start "" "runtime\pythonw.exe" "desktop\gui.pyw" %*
