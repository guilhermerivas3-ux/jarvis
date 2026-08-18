# ◈ J.A.R.V.I.S — Assistente Pessoal de IA

> **Just A Rather Very Intelligent System**

Assistente de IA desktop que entende linguagem natural, decide o que fazer, **executa no seu computador** e **lembra de tudo**. Construído com Python + **Ollama local (qwen2.5:7b)** — 100% offline, sem custo de API, com fallback opcional para GPT-4o.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![IA](https://img.shields.io/badge/IA-Ollama%20qwen2.5--7b-2ea44f)
![Offline](https://img.shields.io/badge/100%25-Local%20%2F%20Offline-2ea44f)
![Linhas](https://img.shields.io/badge/Código-5.294%20linhas-2ea44f)
![Tools](https://img.shields.io/badge/Tools-22-2ea44f)
![Status](https://img.shields.io/badge/Status-Ativo-2ea44f)

![JARVIS UI](docs/screenshots/jarvis_ui_window.png)

---

## 🧠 Arquitetura: Cérebro + Mãos

O Jarvis é um **agente híbrido**: IA local que controla o PC (mãos) + cérebro em nuvem para raciocínio pesado + N8N para integrações de canal.

```
Desktop (UI/voz/automação) → Bridge → OpenClaw (DeepSeek) → N8N (email, Telegram, YouTube)
```

📐 [Documentação completa da arquitetura](docs/ARCHITECTURE.md)

---

## 🚀 O que ele faz

| Capabilidade | Descrição |
|---|---|
| 💬 **Conversa natural** | qwen2.5 (Ollama) com function calling — decide sozinho quais ferramentas usar, **100% offline** |
| 🧠 **Memória em 3 camadas** | Vetorial (ChromaDB) + fatos permanentes + resumos de sessão |
| 🎤 **Voz em tempo real** | Fale com o assistente (STT) e ele responde de volta (TTS) |
| 🖥️ **Controla o PC** | Abre apps, clica, digita, arrasta, tira screenshot (PyAutoGUI) |
| 🌐 **Controla o navegador** | Busca, preenche formulários, extrai texto (Playwright) |
| 💻 **Gera e corrige código** | Build loop: cria → executa → detecta erro → corrige sozinho (até 3x) |
| 🛡️ **Safety system** | Bloqueia comandos perigosos (`rm -rf`, `shutdown`, pipe `curl\|bash`…) |
| 🧩 **22 ferramentas** | De `open_app` a `browser_control`, tudo exposto via function calling |

## 🏗️ Arquitetura

```
┌──────────────────────────────────────────────────────────────┐
│ ui.py (CustomTkinter — HUD estilo sci-fi)                    │
│  └─ input → process() em thread separada → bubbles + voz     │
└───────────────────────────┬──────────────────────────────────┘
                            ▼
┌──────────────────────────────────────────────────────────────┐
│ main.py — Pipeline central (process())                       │
│  1. Meta-queries (resposta imediata)                         │
│  2. Fatos permanentes ("meu nome é…")                        │
│  3. Leitura de arquivo (PDF/DOCX/TXT)                        │
│  4. Recupera memória contextual (3 camadas)                  │
│  5. Loop de tool calling (até 6 rounds)                      │
│     └─ execute_action() → action_router.py (Safety + Registry)│
│  6. Persiste resumo na memória                               │
└──────┬──────────┬──────────┬──────────┬──────────────────────┘
       ▼          ▼          ▼          ▼
    ai.py      memory.py  automation  code_helper.py
  (GPT-4o +   (ChromaDB  (SO básico  (build loop:
   fallback    + JSON)    via subproc) gera→roda→corrige)
   Llama3)
       │          │          │
       ▼          ▼          ▼
 browser_control.py   computer_control.py   audio.py
 (Playwright)         (PyAutoGUI)           (STT/TTS realtime)
```

## 🧠 Sistema de Memória (diferencial)

```
┌─────────────────────────────────────────────────────┐
│ 1. SEMÂNTICA (ChromaDB)   busca vetorial no        │
│    histórico → top-5 relevantes pro contexto        │
│ 2. FATOS (profile_memory.json)  "meu nome é…",     │
│    "eu moro em…" — persistem entre sessões          │
│ 3. RESUMOS (summary_memory.json)  últimas 80        │
│    interações condensadas                           │
└─────────────────────────────────────────────────────┘
```

## 🛠️ Stack

Python 3.12 · **Ollama (qwen2.5:7b local)** · ChromaDB · CustomTkinter · PyAutoGUI · Playwright · sounddevice · OpenAI API (fallback online opcional)

## 📦 Instalação

```bash
pip install -r requirements.txt

# IA local (Ollama)
# 1. Instale o Ollama: https://ollama.com/download/windows
# 2. Baixe o modelo:
ollama pull qwen2.5:7b

# Opcional — memória semântica
pip install chromadb

# Opcional — navegador
playwright install chromium

# Opcional — fallback online (GPT-4o)
set OPENAI_API_KEY=sua_chave_aqui
```

## ▶️ Executar

```bash
# Ponto de inicialização (verifica Python, Ollama e modelo)
iniciar_jarvis.bat

# ou direto:
python main.py
```

## 📁 Estrutura

```
jarvis/
├── main.py              ← Pipeline central (orquestra tudo)
├── router.py            ← Comandos locais sem IA (zero tokens)
├── ai.py                ← Ollama qwen2.5:7b (local) + fallback GPT-4o
├── bridge.py            ← Ponte desktop ↔ OpenClaw (cérebro)
├── tools.py             ← Schema das 22+ ferramentas (function calling)
├── action_router.py     ← Executor + Safety system
├── memory.py            ← Memória: ChromaDB + fatos + resumos
├── stt_local.py         ← Transcrição de voz local (faster-whisper)
├── ui.py                ← Interface HUD sci-fi (CustomTkinter)
├── audio.py             ← Voz realtime (STT local/TTS)
├── browser_control.py   ← Automação de navegador (Playwright)
├── computer_control.py  ← Mouse/teclado (PyAutoGUI)
├── code_helper.py       ← Geração de código com build loop
├── automation.py        ← Ações básicas de SO
├── autolocal/           ← Backup, monitor, watch de pastas (agendados)
├── n8n_workflows/       ← Workflows de canal (test/email/telegram)
└── requirements.txt
```

## 🗺️ Roadmap

- [x] **IA 100% local/offline** (Ollama + qwen2.5:7b, tool calling nativo)
- [x] Memória semântica (ChromaDB)
- [x] Voz em tempo real (STT local, offline)
- [x] Build loop de código
- [x] Safety system
- [x] Router local (comandos sem tokens)
- [x] Automações agendadas (backup, monitor, watch de pastas)
- [x] Bridge com cérebro em nuvem (OpenClaw)
- [x] N8N self-hosted (webhooks de canal)
- [ ] Credenciais de canal: Gmail, Telegram, YouTube
- [ ] Sincronização Obsidian (segundo cérebro) — em andamento

## 📄 Licença

MIT
