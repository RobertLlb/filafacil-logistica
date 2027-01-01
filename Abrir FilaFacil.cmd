@echo off
cd /d "%~dp0"
python -B -m filafacil.ui
if errorlevel 1 pause
