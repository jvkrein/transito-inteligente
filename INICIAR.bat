@echo off
cd /d "%~dp0"
chcp 65001 >nul
.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
if errorlevel 1 goto erro
goto fim
:erro
echo Ocorreu um erro. Confira a mensagem acima.
:fim
pause
