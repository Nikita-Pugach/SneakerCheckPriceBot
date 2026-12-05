@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"

if /i "%~1"=="start" goto start
if /i "%~1"=="stop" goto stop
if /i "%~1"=="status" goto status
if /i "%~1"=="logs" goto logs
if /i "%~1"=="backup" goto backup

:menu
cls
echo =========================================
echo   SneakerCheckPriceBot
echo =========================================
call :show_status
echo.
echo   1. Запустить бота
echo   2. Остановить бота
echo   3. Логи (последние 20 строк)
echo   4. Бэкап базы
echo   0. Выход
echo.
choice /c 12340 /n /m "Выберите пункт: "
if errorlevel 5 goto end
if errorlevel 4 goto backup
if errorlevel 3 goto logs
if errorlevel 2 goto stop
if errorlevel 1 goto start
goto menu

:show_status
docker info >nul 2>&1
if errorlevel 1 (
    echo Docker:  не запущен
) else (
    echo Docker:  работает
)
docker compose ps --format "{{.Name}}  {{.Status}}" 2>nul
exit /b 0

:start
echo.
docker info >nul 2>&1
if not errorlevel 1 goto engine_ready

echo Docker не запущен, открываю Docker Desktop...
start "" "%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe"
set tries=0

:wait_engine
timeout /t 3 /nobreak >nul
docker info >nul 2>&1
if not errorlevel 1 goto engine_ready
set /a tries+=1
if %tries% lss 60 goto wait_engine
echo.
echo Docker не поднялся за три минуты. Откройте Docker Desktop вручную.
goto done

:engine_ready
echo Собираю образ и поднимаю контейнер.
docker compose up -d --build
echo.
docker compose ps
goto done

:stop
echo.
docker compose down
goto done

:status
echo.
call :show_status
goto done

:logs
echo.
docker compose logs --tail 20 --no-color
goto done

:backup
echo.
if not exist ".venv\Scripts\python.exe" (
    echo Не найден .venv, бэкап делать нечем.
    goto done
)
.venv\Scripts\python.exe backup_db.py
goto done

:done
if not "%~1"=="" goto end
echo.
pause
goto menu

:end
endlocal
