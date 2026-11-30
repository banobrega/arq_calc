@echo off
setlocal
chcp 65001 >nul
title arq-calc
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo.
  echo  O arq-calc ainda não foi instalado nesta pasta.
  echo  Execute o instalar.bat primeiro.
  echo.
  pause
  exit /b 1
)

echo.
echo  arq-calc rodando em http://127.0.0.1:5000
echo  O navegador abre em alguns segundos.
echo  Para encerrar, feche esta janela ou pressione Ctrl+C.
echo.

rem Abre o navegador depois que o servidor tiver tempo de subir
start "" /min powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:5000'"

".venv\Scripts\python.exe" run.py
pause
