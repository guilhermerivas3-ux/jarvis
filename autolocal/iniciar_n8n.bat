@echo off
title Jarvis - N8N
rem Chave de encriptacao removida do repo (seguranca). Use variavel de ambiente:
rem   setx N8N_ENCRYPTION_KEY "sua-chave"   (uma vez, no PowerShell/CMD)
set N8N_PORT=5678
n8n start
