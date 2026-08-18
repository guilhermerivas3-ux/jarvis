@echo off
title Build Jarvis EXE
cd /d %~dp0

echo Limpando builds antigos...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist main.spec del /f /q main.spec

echo.
echo Gerando executavel limpo...
python -m PyInstaller --noconfirm --clean --windowed --icon=jarvis.ico main.py

echo.
if exist dist (
    echo Build concluido.
) else (
    echo Falha no build.
)

pause