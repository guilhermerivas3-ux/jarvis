# 🏗️ J.A.R.V.I.S — Architecture

> **Cérebro + Mãos**: um agente de IA híbrido (nuvem + local) com memória unificada.

```
┌─────────────────────────────────────────────────────────────────────┐
│                    JARVIS DESKTOP (MÃOS + PRESENÇA)                  │
│  · UI HUD sci-fi (CustomTkinter) · voz (STT/TTS local)              │
│  · Automação do PC: PyAutoGUI, Playwright, apps, navegador          │
│  · Router local: comandos diretos resolvem com ZERO tokens         │
│  · Automações agendadas: backup, monitor, watch de pastas          │
│  · IA local: Ollama (qwen2.5:7b) p/ tarefas rápidas e offline      │
└───────────────┬─────────────────────────────────┬───────────────────┘
                │ bridge (HTTP/CLI)                │ webhooks
                ▼                                  ▼
┌───────────────────────────────┐   ┌───────────────────────────────┐
│   OPENCLAW (CÉREBRO)          │   │   N8N (INTEGRAÇÕES DE CANAL)  │
│  · Raciocínio forte (DeepSeek)│   │  · Email (Gmail), Telegram,   │
│  · Memória Obsidian (semântica)│  │    YouTube, Sheets            │
│  · Agenda/cron, lembretes     │   │  · 400+ conectores low-code    │
│  · Canais: Telegram, webchat  │   │  · Webhooks p/ o cérebro       │
└───────────────────────────────┘   └───────────────────────────────┘
```

## Principio de design

**Nunca duplicar o cérebro.** Cada camada faz o que faz melhor:

| Camada | Papel | O que faz |
|---|---|---|
| **Desktop (mãos)** | Execução local | UI, voz, mouse/teclado, apps, navegador, tarefas offline, comandos instantâneos |
| **OpenClaw (cérebro)** | Raciocínio | Planejamento, análises, planilhas, memória de longo prazo, agenda, canais remotos |
| **N8N (canais)** | Integração | Email, Telegram, YouTube, Sheets — conectores prontos, sem código |

## Fluxo de uma requisição

```
Usuário digita/fala no desktop
  │
  ├─ Router local detecta comando direto?  ("abre spotify")
  │    └─ Executa localmente → ZERO tokens gastos ✅
  │
  ├─ Tarefa rápida/offline? (código, automação simples)
  │    └─ Ollama local (qwen2.5:7b) → executa ✅
  │
  └─ Tarefa de raciocínio pesado? (planejamento, análise)
       └─ Bridge → OpenClaw (DeepSeek) → resposta volta pro desktop
            └─ Se envolver canal externo → N8N executa (webhook) ✅
```

## Memória unificada (Obsidian)

- **Vault** `Obsidian/brain/` é a fonte única de verdade de longo prazo
- O cérebro (OpenClaw) consolida conversas no vault (cron a cada 6h)
- O desktop pode gravar notas (create_note) no mesmo vault
- Recuperação semântica: contexto relevante entra no prompt sem gastar tokens à toa

## Componentes-chave do desktop

| Módulo | Função |
|---|---|
| `main.py` | Pipeline central: router local → IA → execução → persistência |
| `router.py` | 30+ padrões de intenção local (zero tokens) |
| `ai.py` | Provider Ollama (tool calling nativo) + fallback GPT |
| `bridge.py` | Ponte desktop ↔ OpenClaw (sessão `jarvis-desktop`) |
| `action_router.py` | 22+ tools com Safety system (bloqueia comandos perigosos) |
| `memory.py` | ChromaDB (vetorial) + fatos + resumos |
| `stt_local.py` | Transcrição local (faster-whisper, offline) |
| `ui.py` | HUD sci-fi 3 colunas (CustomTkinter) |
| `autolocal/` | Backup, monitor de sistema, watch de pastas (agendados) |
| `n8n_workflows/` | Workflows de canal (test, email, telegram) |

## Decisões técnicas

- **IA local**: qwen2.5:7b (Ollama) — suporta tool calling (llama3 não suporta); 7B cabe na VRAM (GTX 1660 6GB)
- **Custo**: ~$0.03 por dia de uso intenso (DeepSeek) + zero nas automações locais
- **N8N 2.x**: import via CLI exige `webhookId` no nó Webhook (senão o endpoint não registra)
- **Segurança**: toda ação externa (email/WhatsApp/YouTube) exige confirmação explícita
