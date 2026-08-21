@echo off
title J.A.R.V.I.S v4.5
cd /d "%~dp0"
chcp 65001 >nul

echo.
echo  ============================================
echo    J.A.R.V.I.S v4.5 - Inicializacao
echo    IA local offline (Ollama + qwen2.5)
echo  ============================================
echo.

REM --- Garante servidor Ollama ativo ---
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 start "Ollama" "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"

REM --- Verifica modelo qwen2.5 ---
ollama list >nul 2>&1
if errorlevel 1 echo [*] Atencao: modelo qwen2.5 nao encontrado. Rode: ollama pull qwen2.5:7b

echo.
echo  [OK] Sistema pronto. Iniciando J.A.R.V.I.S...
echo.
python main.py
pause
