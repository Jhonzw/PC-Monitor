@echo off
REM PC Monitor - modo depuracao: roda como admin COM console pra mostrar erros.
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
echo Rodando PC Monitor (admin)... feche a janela do widget para sair.
C:\Python314\python.exe widget.py
echo.
echo (processo encerrado)
pause
