# ◈ J.A.R.V.I.S — Assistente Pessoal de IA

> **Just A Rather Very Intelligent System**

Assistente de IA desktop que entende linguagem natural, decide o que fazer, **executa no seu computador** e **lembra de tudo**. Construído com Python + GPT-4o (function calling).

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![GPT-4o](https://img.shields.io/badge/IA-GPT--4o-412991?logo=openai&logoColor=white)
![Linhas](https://img.shields.io/badge/Código-5.294%20linhas-2ea44f)
![Tools](https://img.shields.io/badge/Tools-22-2ea44f)
![Status](https://img.shields.io/badge/Status-Ativo-2ea44f)

---

## 🚀 O que ele faz

| Capabilidade | Descrição |
|---|---|
| 💬 **Conversa natural** | GPT-4o com function calling — decide sozinho quais ferramentas usar |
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

Python 3.12 · OpenAI API (GPT-4o) · ChromaDB · CustomTkinter · PyAutoGUI · Playwright · sounddevice · Ollama (fallback offline)

## 📦 Instalação

```bash
pip install -r requirements.txt

# Opcional — memória semântica
pip install chromadb

# Opcional — voz realtime
# (já incluso no requirements.txt)

# Opcional — navegador
playwright install chromium

# Chave da API
set OPENAI_API_KEY=sua_chave_aqui
```

## ▶️ Executar

```bash
python main.py
```

## 📁 Estrutura

```
jarvis/
├── main.py              ← Pipeline central (orquestra tudo)
├── ai.py                ← GPT-4o + fallback Llama3 (Ollama)
├── tools.py             ← Schema das 22 ferramentas (function calling)
├── action_router.py     ← Executor + Safety system (bloqueia comandos perigosos)
├── memory.py            ← Memória: ChromaDB + fatos + resumos
├── ui.py                ← Interface HUD (CustomTkinter, 3 colunas)
├── audio.py             ← Voz realtime (STT/TTS)
├── browser_control.py   ← Automação de navegador (Playwright)
├── computer_control.py  ← Mouse/teclado (PyAutoGUI)
├── code_helper.py       ← Geração de código com build loop
├── automation.py        ← Ações básicas de SO
├── file_reader.py       ← Leitura de PDF, DOCX, TXT…
└── requirements.txt
```

## 🗺️ Roadmap

- [x] Memória semântica (ChromaDB)
- [x] Voz em tempo real
- [x] Build loop de código
- [x] Safety system
- [ ] Integração N8N (cliente pronto, aguardando wiring) — `api_client.py`
- [ ] Seleção inteligente de executor LOCAL/GPT/N8N — `executor_selector.py`
- [ ] Sincronização com Obsidian (segundo cérebro)
- [ ] Integração DeepSeek como provider alternativo

## 📄 Licença

MIT
