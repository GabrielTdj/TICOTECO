@echo off
setlocal
title SOCIAL COMMERCE AI - GESTOR DE OPERACAO
cd /d "%~dp0"

:menu
cls
echo ===============================================================================
echo                SOCIAL COMMERCE AI - PAINEL DE INICIALIZACAO
echo ===============================================================================
echo.
echo Selecione a operacao desejada:
echo.
echo   [1] Iniciar CLI Principal (Menu Interativo LangGraph)
echo   [2] Iniciar Servidor Telegram 24/7 (Long Polling)
echo   [3] Executar Diagnostico de Prontidao (check_readiness.py)
echo   [4] Executar Migracoes do Banco de Dados (run_migrations.py)
echo   [5] Executar Todos os Testes Automatizados (Pytest)
echo   [0] Sair
echo.
echo ===============================================================================

set "PYTHON_EXE=.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
    set "PYTHON_EXE=python"
)

choice /c 123450 /m "Pressione o numero da opcao desejada [1, 2, 3, 4, 5 ou 0]: "

if errorlevel 6 goto opt_exit
if errorlevel 5 goto opt_pytest
if errorlevel 4 goto opt_migrations
if errorlevel 3 goto opt_readiness
if errorlevel 2 goto opt_server
if errorlevel 1 goto opt_cli

:opt_cli
cls
echo [INFO] Iniciando CLI Principal...
echo.
"%PYTHON_EXE%" main.py
echo.
pause
goto menu

:opt_server
cls
echo [INFO] Iniciando Servidor Telegram Bot 24/7...
echo.
"%PYTHON_EXE%" server.py
echo.
pause
goto menu

:opt_readiness
cls
echo [INFO] Executando Diagnostico de Prontidao...
echo.
"%PYTHON_EXE%" check_readiness.py
echo.
pause
goto menu

:opt_migrations
cls
echo [INFO] Executando Migracoes...
echo.
"%PYTHON_EXE%" database\run_migrations.py
echo.
pause
goto menu

:opt_pytest
cls
echo [INFO] Executando Suite de Testes...
echo.
if exist ".venv\Scripts\pytest.exe" (
    .venv\Scripts\pytest.exe -v
) else (
    pytest -v
)
echo.
pause
goto menu

:opt_exit
exit /b 0
