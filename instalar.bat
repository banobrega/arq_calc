@echo off
setlocal
chcp 65001 >nul
title Instalador do arq-calc
cd /d "%~dp0"

echo.
echo  Instalador do arq-calc
echo  ======================
echo.

if not exist "requirements.txt" goto :fora_da_pasta
if not exist "run.py" goto :fora_da_pasta

rem ------------------------------------------------------------------
rem 1. Procurar o Python 3.11 ou mais recente
rem ------------------------------------------------------------------
echo  [1/4] Procurando o Python 3.11 ou mais recente...
call :procurar_python
if defined PY goto :python_ok

echo.
echo  Não encontrei o Python 3.11 ou mais recente neste computador.
where winget >nul 2>&1
if errorlevel 1 goto :sem_python

echo.
choice /c SN /m " Quer instalar o Python 3.12 agora pelo winget"
if errorlevel 2 goto :sem_python

echo.
echo  Instalando o Python 3.12. O winget pode pedir que você aceite os termos dele.
winget install --id Python.Python.3.12 -e --source winget
call :procurar_python
if defined PY goto :python_ok

echo.
echo  O Python foi instalado, mas esta janela ainda não o enxerga.
echo  Feche esta janela e execute o instalar.bat de novo.
goto :fim_com_erro

:python_ok
for /f "delims=" %%v in ('%PY% -c "import platform; print(platform.python_version())"') do set "VERSAO=%%v"
echo        Python %VERSAO% encontrado.

rem ------------------------------------------------------------------
rem 2. Criar o ambiente virtual
rem ------------------------------------------------------------------
echo.
echo  [2/4] Preparando o ambiente virtual na pasta .venv...
if exist ".venv\Scripts\python.exe" (
  echo        O ambiente já existe, vou reaproveitá-lo.
  goto :venv_ok
)
%PY% -m venv .venv
if errorlevel 1 goto :erro_venv
:venv_ok
set "VPY=%~dp0.venv\Scripts\python.exe"

rem ------------------------------------------------------------------
rem 3. Instalar as dependências
rem ------------------------------------------------------------------
echo.
echo  [3/4] Instalando as dependências...
"%VPY%" -m pip install --upgrade pip --quiet
"%VPY%" -m pip install -r requirements.txt --quiet
if errorlevel 1 goto :erro_pip
echo        Dependências instaladas.

rem ------------------------------------------------------------------
rem 4. Opcionais: testes e atalho
rem ------------------------------------------------------------------
echo.
echo  [4/4] Etapas opcionais
echo.
choice /c SN /m " Quer rodar os testes automatizados"
if errorlevel 2 goto :pula_testes
"%VPY%" -m pip install -r requirements-dev.txt --quiet
if errorlevel 1 goto :erro_pip
"%VPY%" -m pytest -q
if errorlevel 1 (
  echo.
  echo  Algum teste falhou. O app ainda pode abrir, mas vale conferir a saída acima.
)
:pula_testes

echo.
choice /c SN /m " Quer criar um atalho do arq-calc na área de trabalho"
if errorlevel 2 goto :pula_atalho
powershell -NoProfile -Command "$d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'arq-calc.lnk')); $s.TargetPath='%~dp0iniciar.bat'; $s.WorkingDirectory='%~dp0'; $s.Save()"
if errorlevel 1 (
  echo        Não consegui criar o atalho. Use o iniciar.bat desta pasta.
) else (
  echo        Atalho criado na área de trabalho.
)
:pula_atalho

echo.
echo  Instalação concluída.
echo  Para abrir o arq-calc depois, use o iniciar.bat desta pasta.
echo.
choice /c SN /m " Quer abrir o arq-calc agora"
if errorlevel 2 goto :fim
call "%~dp0iniciar.bat"
goto :fim

rem ------------------------------------------------------------------
rem Sub-rotina: define PY com o primeiro Python 3.11+ encontrado
rem ------------------------------------------------------------------
:procurar_python
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if not errorlevel 1 (
  set "PY=py -3"
  exit /b 0
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
if not errorlevel 1 (
  set "PY=python"
  exit /b 0
)
exit /b 1

rem ------------------------------------------------------------------
rem Mensagens de erro
rem ------------------------------------------------------------------
:fora_da_pasta
echo  Não encontrei os arquivos do projeto ao lado deste instalador.
echo  Coloque o instalar.bat dentro da pasta arq-calc, junto do run.py, e execute de novo.
goto :fim_com_erro

:sem_python
echo.
echo  Instale o Python 3.11 ou mais recente em https://www.python.org/downloads/
echo  Durante a instalação, marque a opção "Add python.exe to PATH".
echo  Depois, execute o instalar.bat de novo.
goto :fim_com_erro

:erro_venv
echo.
echo  Não consegui criar o ambiente virtual.
echo  Confira se a pasta não está protegida contra escrita e tente de novo.
goto :fim_com_erro

:erro_pip
echo.
echo  Não consegui instalar as dependências.
echo  Confira sua conexão com a internet e execute o instalar.bat de novo.
goto :fim_com_erro

:fim_com_erro
echo.
pause
exit /b 1

:fim
echo.
pause
exit /b 0
