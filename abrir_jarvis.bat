@echo off
title JARVIS v3
cd /d %~dp0

REM ── Descomente para definir a chave OpenAI aqui ───────────────────────────
REM set OPENAI_API_KEY=sk-sua-chave-aqui

REM ── Verifica instalação básica ────────────────────────────────────────────
python -c "import customtkinter" >nul 2>&1
if errorlevel 1 (
    echo Instalando dependencias pela primeira vez...
    pip install -r requirements.txt -q
)

echo.
echo  ◈ J.A.R.V.I.S v3 — Iniciando sistema...
echo.
python main.py
pause
