@echo off
title J.A.R.V.I.S v4.5
cd /d %~dp0
chcp 65001 >nul

echo.
echo  ============================================
echo    J.A.R.V.I.S v4.5 - Inicializacao
echo    IA local offline (Ollama + qwen2.5)
echo  ============================================
echo.

REM --- Verifica Python ---
python --version >nul 2>&1
if errorlevel 1 (
    echo  [X] Python nao encontrado. Instale em https://python.org
    pause
    exit /b 1
)

REM --- Verifica dependencias ---
python -c "import customtkinter" >nul 2>&1
if errorlevel 1 (
    echo  [*] Instalando dependencias...
    pip install -r requirements.txt -q
)

REM --- Verifica Ollama ---
where ollama >nul 2>&1
if errorlevel 1 (
    echo  [X] Ollama nao encontrado. Instale em https://ollama.com
    pause
    exit /b 1
)

REM --- Garante servidor Ollama ativo ---
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo  [*] Iniciando servidor Ollama...
    start "" "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"
    timeout /t 4 /nobreak >nul
)

REM --- Verifica modelo local ---
"%LOCALAPPDATA%\Programs\Ollama\ollama.exe" list 2>nul | findstr /i "qwen2.5" >nul
if errorlevel 1 (
    echo  [*] Baixando modelo qwen2.5:7b (primeira vez, ~4.7GB)...
    "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" pull qwen2.5:7b
)

echo.
echo  [OK] Sistema pronto. Iniciando J.A.R.V.I.S...
echo.
python main.py
pause
