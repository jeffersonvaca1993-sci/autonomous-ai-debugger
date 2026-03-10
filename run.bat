@echo off
rem Define la página de códigos a UTF-8 para manejar caracteres especiales.
chcp 65001 >nul
cls

TITLE Depurador LaTeX con IA - Lanzador

echo ----------------------------------------------------
echo  Lanzador Universal para Depurador LaTeX con IA
echo ----------------------------------------------------
echo.
echo [1/2] Verificando la instalacion de Python...

rem Intenta usar el lanzador de Python 'py' primero, que es más moderno.
set "PYTHON_CMD=py -3"
%PYTHON_CMD% --version >nul 2>nul
if %errorlevel% neq 0 (
    rem Si 'py' falla, intentar con 'python', que es el estándar.
    set "PYTHON_CMD=python"
    %PYTHON_CMD% --version >nul 2>nul
    if %errorlevel% neq 0 (
        echo.
        echo ========================= ERROR ========================="
        echo  Python no esta instalado o no se encuentra en el PATH.
        echo  Por favor, instala Python (version 3.6 o superior)
        echo  y asegurate de marcar la opcion "Add Python to PATH".
        echo ======================================================="
        goto :end_script
    )
)

echo ... Python encontrado (Usando el comando: '%PYTHON_CMD%').
echo.
echo [2/2] Ejecutando el script del lanzador (lanzador.py)...
echo.

rem Usa la variable PYTHON_CMD para ejecutar el lanzador.
%PYTHON_CMD% lanzador.py
set "LANZADOR_ERROR=%errorlevel%"

rem Comprueba si el lanzador terminó con un error.
if %LANZADOR_ERROR% neq 0 (
    echo.
    echo ========================= ERROR ========================="
    echo  El proceso fallo durante la ejecucion.
    echo  Revisa el mensaje de error de arriba para mas detalles.
    echo ======================================================="
)

:end_script
echo.
echo El proceso ha finalizado. Pulsa una tecla para salir.
pause >nul 