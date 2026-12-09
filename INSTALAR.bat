@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if not exist requirements.txt (
    echo Coloque este arquivo na pasta que contem app.py e requirements.txt.
    goto erro
)
set "PYVER="
for %%V in (3.12 3.11 3.13) do (
    if not defined PYVER (
        py -%%V -c "import sys, struct; assert sys.platform == 'win32' and struct.calcsize('P') == 8 and not getattr(sys, 'abiflags', '').endswith('t')" >nul 2>&1
        if not errorlevel 1 set "PYVER=%%V"
    )
)
if not defined PYVER (
    echo Python compativel de 64 bits nao encontrado.
    echo Instale Python 3.12 x64 pelo endereco oficial:
    echo https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe
    echo Depois feche o CMD e execute este instalador novamente.
    goto erro
)
echo Python selecionado: %PYVER%
if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe -c "import sys,struct; assert '.'.join(map(str,sys.version_info[:2])) == '%PYVER%' and struct.calcsize('P') == 8 and not getattr(sys,'abiflags','').endswith('t')" >nul 2>&1
    if errorlevel 1 (
        echo Recriando apenas o ambiente virtual .venv...
        rmdir /s /q .venv
        if exist .venv goto erro
    )
)
if not exist .venv\Scripts\python.exe (
    py -%PYVER% -m venv .venv
    if errorlevel 1 goto erro
)
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto erro
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto erro
.venv\Scripts\python.exe -m pip check
if errorlevel 1 goto erro
echo Instalacao concluida. Execute INICIAR.bat.
pause
exit /b 0
:erro
echo Instalacao nao concluida. Confira a mensagem acima.
pause
exit /b 1
