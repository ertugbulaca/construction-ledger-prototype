@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d "%~dp0"
title Build Ledger - Insaat Yonetim Paneli

echo ============================================================
echo   BUILD LEDGER - INSAAT YONETIM PANELI (WINDOWS)
echo ============================================================
echo.

if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo [OK] .env dosyasi olusturuldu.
    )
)

set "PY_CMD="
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 --version >nul 2>nul
    if !errorlevel!==0 set "PY_CMD=py -3"
)
if not defined PY_CMD (
    where python >nul 2>nul
    if %errorlevel%==0 (
        python --version >nul 2>nul
        if !errorlevel!==0 set "PY_CMD=python"
    )
)

if not defined PY_CMD (
    echo [HATA] Bilgisayarda Python 3 bulunamadi!
    echo Lutfen https://www.python.org/downloads/ adresinden Python 3 kurun.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    if exist ".venv" (
        echo [HATA] .venv klasoru mevcut ancak Python bulunamadi.
        echo Mevcut ortam korunuyor; duzeltin veya kendiniz kaldirip tekrar deneyin.
        pause
        exit /b 1
    )
    echo [1/2] Python sanal ortami olusturuluyor...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [HATA] Sanal ortam olusturulamadi.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import fastapi, uvicorn, sqlalchemy, pydantic, pydantic_settings, bcrypt, jwt, pdfplumber, multipart, dotenv, httpx, pytest" >nul 2>nul
if errorlevel 1 (
    echo [2/2] Gerekli Python paketleri kuruluyor...
    ".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
    if errorlevel 1 (
        echo [HATA] Paket kurulumu basarisiz oldu.
        pause
        exit /b 1
    )
)

if not exist "frontend\dist\index.html" (
    where npm >nul 2>nul
    if %errorlevel%==0 (
        echo [BILGI] Frontend derleniyor...
        call npm --prefix frontend install
        call npm --prefix frontend run build
    ) else (
        echo [UYARI] frontend\dist bulunamadi ve Node.js kurulu degil.
        echo Lutfen Node.js kurup tekrar calistirin.
        pause
        exit /b 1
    )
)

echo.
echo [OK] Sunucu baslatiliyor: http://127.0.0.1:8000
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

echo.
echo Sunucu durduruldu.
pause
