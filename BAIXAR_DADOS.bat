@echo off
cd /d "%~dp0"
chcp 65001 >nul
.venv\Scripts\python.exe baixar.py
if errorlevel 1 goto erro
goto fim
:erro
echo Ocorreu um erro. Confira a mensagem acima.
:fim
pause
