@echo off
cd /d "%~dp0"
chcp 65001 >nul
.venv\Scripts\python.exe preparar_artesp.py
if errorlevel 1 goto erro
.venv\Scripts\python.exe treinamento.py --arvores 40
if errorlevel 1 goto erro
echo Treinamento concluido.
goto fim
:erro
echo Ocorreu um erro. Confira a mensagem acima.
:fim
pause
