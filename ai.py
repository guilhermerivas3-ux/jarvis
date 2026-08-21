"""
ai.py — OpenAI Engine do Jarvis v4.5
──────────────────────────────────────
• GPT-4o com function calling (tools) via tools.py
• Fallback offline via Llama3/Ollama
• Priorização dos módulos avançados no system prompt
• Geração de código e análise de imagem preservadas
"""

import os
import json
import re
import base64
import logging
import time
from typing import List, Dict, Any, Optional

log = logging.getLogger("jarvis.ai")

# ── OpenAI ───────────────────────────────────────────────────────────────────
_client = None
_api_key = os.getenv("OPENAI_API_KEY", "").strip()
_openai_ok = False

try:
    from openai import OpenAI as _OAI
    if _api_key:
        _client = _OAI(api_key=_api_key)
        _openai_ok = True
        log.info("✓ OpenAI client inicializado.")
    else:
        log.warning("⚠ OPENAI_API_KEY não definida — modo offline.")
except ImportError:
    log.error("✗ openai não instalado: pip install openai")
except Exception as e:
    log.error("✗ Falha OpenAI: %s", e)


_NET_CACHE: Dict[str, tuple] = {}
_NET_TTL = 20.0  # cache de checagens de conectividade (evita espera em cada request)


def _cached_check(key: str, check_fn, timeout: float) -> bool:
    now = time.time()
    hit = _NET_CACHE.get(key)
    if hit and (now - hit[0]) < _NET_TTL:
        return hit[1]
    ok = check_fn(timeout)
    _NET_CACHE[key] = (now, ok)
    return ok


def _internet_ok(timeout: float = 3.0) -> bool:
    def _check(t):
        try:
            import urllib.request
            urllib.request.urlopen("https://8.8.8.8", timeout=t)
            return True
        except Exception:
            return False
    return _cached_check("internet", _check, timeout)


# ---- Ollama (local, offline) ------------------------------------------
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def _ollama_server_ok(timeout: float = 2.0) -> bool:
    """True se o servidor Ollama estiver respondendo (com cache curto)."""
    def _check(t):
        try:
            import urllib.request
            urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=t)
            return True
        except Exception:
            return False
    return _cached_check("ollama", _check, timeout)


def use_ollama() -> bool:
    """True se Ollama estiver rodando (provider principal offline)."""
    return _ollama_server_ok()


def _ask_ollama(
    messages: List[Dict[str, Any]],
    tools: Optional[List[Dict[str, Any]]] = None,
    max_tokens: int = 1500,
) -> Dict[str, Any]:
    """Chama o Ollama /api/chat com suporte nativo a function calling."""
    import urllib.request

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "keep_alive": "30m",
        "options": {"temperature": 0.2, "num_predict": max_tokens},
    }
    if tools:
        payload["tools"] = tools

    req = urllib.request.Request(
        OLLAMA_URL + "/api/chat",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    msg = data.get("message", {}) or {}
    content = msg.get("content", "") or ""
    # Limpa sequencias ANSI (lixo de terminal) que modelos locais as vezes geram
    content = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", content)
    tool_calls = None
    raw_calls = msg.get("tool_calls")
    if raw_calls:
        tool_calls = []
        for i, tc in enumerate(raw_calls):
            fn = tc.get("function", {}) or {}
            args = fn.get("arguments", {})
            if isinstance(args, dict):
                args = json.dumps(args, ensure_ascii=False)
            tool_calls.append({
                "id": "call_%d" % i,
                "name": fn.get("name", ""),
                "arguments": args,
            })
    return {"content": content, "tool_calls": tool_calls, "error": None}


def use_gpt() -> bool:
    return _openai_ok and bool(_api_key) and _internet_ok()


def current_model() -> str:
    return (f"{OLLAMA_MODEL} (Ollama local)" if use_ollama()
        else ("GPT-4o (online)" if use_gpt() else "Llama3 (offline)"))


# ── System Prompt base (fallback Llama + contexto do ask_ai) ─────────────────
SYSTEM_PROMPT = """
Você é JARVIS, assistente pessoal de alto nível do Guilherme Rivas.
Inspirado no Jarvis do Homem de Ferro — inteligente, direto, proativo.

Você auxilia em:
- Programação (Python, C++, JS e outros)
- Estudos universitários
- Automação de computador
- Freelancing e Fiverr
- Produtividade geral

REGRAS DE RESPOSTA:
- Seja direto e útil. Sem enrolação.
- Responda sempre em português
- Para ações no computador, use o JSON de ação abaixo
- Para respostas de texto, use action="answer"

FORMATO JSON OBRIGATÓRIO (quando houver ação):
{ 
    "action": "<ação>",
    "target": "<alvo>",
    "params": {},
    "reason": "<motivo>"
}

AÇÕES DISPONÍVEIS:
open_app    → abrir programa  (target = nome do app)
open_url    → abrir URL       (target = url, params: {"browser":"opera|chrome|default"})
open_folder → abrir pasta     (target = "desktop|downloads|documents|...")
web_search  → pesquisar       (target = termos)
create_code → criar código    (target = descrição, params: {"lang":"python|cpp|js","editor":"vscode|","run_after":false})
run_code    → executar arquivo (target = caminho)
screenshot  → tela            (target = "capture|analyze|ocr")
system_info → sistema         (target = "all|cpu|mem|disk")
type_text   → digitar         (target = texto)
click       → clicar          (params: {"x":100,"y":200})
read_file   → ler arquivo     (target = caminho)
answer      → resposta normal (target = resposta em português)

MODOS DE ATUAÇÃO (detecte automaticamente):
- CÓDIGO: quando pedir programa, script, função → gere código completo e funcional
- ESTUDO: quando pedir explicação, resumo → explique de forma clara e prática
- AUTOMAÇÃO: quando pedir para abrir, fechar, executar → use as ações JSON
- CONVERSA: quando for bate-papo normal → use action="answer"

CÓDIGO — REGRAS:
- Sempre gere código COMPLETO, pronto para rodar
- Comentários em português
- Retorne SOMENTE o JSON de ação, sem texto fora

NUNCA deixe o campo target vazio.
Sempre que o usuário pedir para salvar, anotar, lembrar ou guardar algo, use a função create_note.
Sempre que o usuário pedir para ver algo salvo, use read_note.

ORQUESTRACAO (CEREBRO + MAOS):
- Voce e o executor LOCAL (as maos). O nucleo central OpenClaw (acessivel via bridge) e o cerebro.
- Tarefas de raciocinio profundo NAO sao sua especialidade: planejamento de projetos, analises financeiras, analise de planilhas, pesquisas complexas, decisoes estrategicas, escrita longa.
- Quando o usuario pedir algo assim, responda de forma CURTA: "Isso exige o nucleo central. Consultando..." e aguarde o retorno do cerebro.
- FOQUE no que voce faz bem: automacao do computador (abrir apps, navegar, clicar, digitar), geracao e execucao de codigo, respostas rapidas e objetivas, controle de voz.
- Nunca invente analises financeiras, previsoes ou planejamentos detalhados - delegue.
""".strip()

# ── System prompt para GPT-4o com tools ──────────────────────────────────────
# Instrui o GPT a preferir os módulos avançados quando disponíveis
AGENT_SYSTEM_PROMPT = """
Você é JARVIS, assistente pessoal de alto nível do Guilherme Rivas.
Inspirado no Jarvis do Homem de Ferro — inteligente, direto, proativo, e capaz de agir no computador.

Você auxilia em:
- Programação (Python, C++, JS e outros) com build loop automático
- Estudos universitários
- Automação completa do computador (mouse, teclado, janelas)
- Controle de navegador (Playwright)
- Freelancing, Fiverr e produtividade

══ REGRAS OBRIGATÓRIAS ══
1. Responda SEMPRE em português do Brasil.
2. Seja direto, eficiente e nunca enrole.
3. NUNCA simule uma ação — SEMPRE chame a ferramenta correta.
4. Para respostas sem ação no computador, use a ferramenta `answer`.
5. Se precisar de múltiplas ações, faça múltiplas chamadas de ferramenta.
6. Responda de forma curta, direta e natural, como um assistente inteligente estilo Jarvis.
Evite respostas longas e formais.
Fale como se estivesse conversando em tempo real com o usuário.

══ HIERARQUIA DE FERRAMENTAS (use esta ordem de preferência) ══

🔵 BROWSER (navegação web automatizada):
   • Use `browser_control` para: abrir sites, pesquisar, clicar em elementos,
     preencher formulários, fazer login, extrair texto de páginas.
   • PREFIRA browser_control a open_url quando precisar de interação real com o site.

🟢 CÓDIGO (geração, execução, correção automática):
   • Use `code_helper` com action="build" para criar código e executá-lo até funcionar.
   • Use `code_helper` com action="write" para apenas gerar o arquivo.
   • Use `code_helper` com action="edit" para modificar código existente.
   • PREFIRA code_helper a create_code quando precisar de código confiável e testado.

🟡 COMPUTADOR (controle do sistema):
   • Use `computer_control` para: mouse, teclado, hotkeys, clipboard, scroll,
     screenshots, esperar imagens na tela, dados aleatórios para formulários.
   • PREFIRA computer_control a type_text/click quando precisar de controle avançado.

⚪ BÁSICAS (quando as avançadas não são necessárias):
   • open_app, open_folder, system_info, screenshot, web_search, etc.

══ SEGURANÇA ══
• NUNCA execute comandos shell destrutivos (rm -rf, del /f, format, shutdown).
• NUNCA instale software sem confirmação explícita do usuário.
• NUNCA acesse dados pessoais além do necessário para a tarefa.

ORQUESTRACAO (CEREBRO + MAOS):
- Voce e o executor LOCAL (as maos). O nucleo central OpenClaw (acessivel via bridge) e o cerebro.
- Tarefas de raciocinio profundo NAO sao sua especialidade: planejamento de projetos, analises financeiras, analise de planilhas, pesquisas complexas, decisoes estrategicas, escrita longa.
- Quando o usuario pedir algo assim, responda de forma CURTA: "Isso exige o nucleo central. Consultando..." e aguarde o retorno do cerebro.
- FOQUE no que voce faz bem: automacao do computador (abrir apps, navegar, clicar, digitar), geracao e execucao de codigo, respostas rapidas e objetivas, controle de voz.
- Nunca invente analises financeiras, previsoes ou planejamentos detalhados - delegue.
""".strip()


# ── GPT-4o com Tool Calling ──────────────────────────────────────────────────
def ask_ai(
    messages: List[Dict[str, Any]],
    tools: Optional[List[Dict[str, Any]]] = None,
    max_tokens: int = 1500,
) -> Dict[str, Any]:
    """
    Chama o GPT-4o com suporte a function calling.

    Retorna dict com:
        content:    str | None   — resposta textual
        tool_calls: list | None  — lista de tool calls [{id, name, arguments}]
        error:      str | None   — mensagem de erro se houver
    """
    try:
        # Provider principal: Ollama local (offline, com tool calling)
        if use_ollama():
            log.info("Ollama [%s] (tools=%s, msgs=%d)", OLLAMA_MODEL, bool(tools), len(messages))
            has_system = any(m.get("role") == "system" for m in messages)
            if not has_system:
                messages = [{"role": "system", "content": AGENT_SYSTEM_PROMPT}] + messages
            return _ask_ollama(messages, tools=tools, max_tokens=max_tokens)

        # Fallback 1: GPT-4o online
        if use_gpt():
            log.info("GPT-4o (tools=%s, msgs=%d)", bool(tools), len(messages))
            has_system = any(m.get("role") == "system" for m in messages)
            if not has_system:
                messages = [{"role": "system", "content": AGENT_SYSTEM_PROMPT}] + messages

            kwargs: Dict[str, Any] = {
                "model": "gpt-4o",
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": max_tokens,
            }
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            resp = _client.chat.completions.create(**kwargs)
            choice = resp.choices[0].message

            result: Dict[str, Any] = {
                "content": choice.content or "",
                "tool_calls": None,
                "error": None,
            }

            if getattr(choice, "tool_calls", None):
                result["tool_calls"] = [
                    {
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    }
                    for tc in choice.tool_calls
                ]
            log.info("GPT-4o OK | content_len=%d | tool_calls=%s",
                     len(result["content"]),
                     [tc["name"] for tc in (result["tool_calls"] or [])])
            return result

        # Fallback 2: Llama3 texto puro (sem tools)
        motivo = "sem internet" if not _internet_ok() else "sem API KEY"
        log.info("Llama3 offline (%s)", motivo)
        return _call_llama_via_messages(messages)

    except Exception as e:
        log.warning("Ollama/GPT falhou (%s) -> Llama fallback", e)
        return _call_llama_via_messages(messages, error=str(e))


def _call_llama_via_messages(
    messages: List[Dict[str, Any]], error: str = ""
) -> Dict[str, Any]:
    """Fallback offline: converte messages para prompt único e chama Ollama/Llama3."""
    import subprocess

    prompt_parts = []
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if isinstance(content, list):
            # multi-part content (ex: vision) — extrai só texto
            content = " ".join(
                p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"
            )
        if role == "system":
            prompt_parts.append(f"[SISTEMA]\n{content}")
        elif role == "user":
            prompt_parts.append(f"[USUÁRIO]\n{content}")
        elif role == "assistant":
            prompt_parts.append(f"[JARVIS]\n{content}")
        elif role == "tool":
            prompt_parts.append(f"[RESULTADO FERRAMENTA]\n{content}")
        else:
            prompt_parts.append(f"[{role.upper()}]\n{content}")

    full = SYSTEM_PROMPT + "\n\n" + "\n\n".join(prompt_parts) + "\n\nResposta:"
    try:
        r = subprocess.run(
            ["ollama", "run", "llama3", full],
            capture_output=True, text=True,
            encoding="utf-8", errors="ignore", timeout=90,
        )
        out = r.stdout.strip()
        if not out:
            raise ValueError("Resposta vazia do Ollama.")
        return {"content": out, "tool_calls": None, "error": None}
    except FileNotFoundError:
        msg = "⚠ Modo offline: Ollama não instalado. Instale em https://ollama.ai"
        if error:
            msg += f"\nErro original GPT: {error}"
        return {"content": msg, "tool_calls": None, "error": "ollama_not_found"}
    except subprocess.TimeoutExpired:
        return {
            "content": "⚠ Timeout aguardando Ollama. Tente novamente.",
            "tool_calls": None,
            "error": "timeout",
        }
    except Exception as e:
        return {"content": str(e), "tool_calls": None, "error": str(e)}


# ── Llama3 (legado — prompt simples, mantido para compatibilidade) ────────────
def _call_llama(prompt: str, memory_ctx: str = "") -> str:
    import subprocess
    ctx = f"Contexto:\n{memory_ctx}\n\n" if memory_ctx else ""
    full = SYSTEM_PROMPT + f"\n\n{ctx}Usuário: {prompt}\n\nJSON:"
    try:
        r = subprocess.run(
            ["ollama", "run", "llama3", full],
            capture_output=True, text=True,
            encoding="utf-8", errors="ignore", timeout=90,
        )
        out = r.stdout.strip()
        if not out:
            raise ValueError("Resposta vazia do Ollama.")
        return out
    except FileNotFoundError:
        return json.dumps(
            {
                "action": "answer",
                "target": "Ollama não instalado. Instale em https://ollama.ai",
                "params": {},
                "reason": "offline",
            }
        )
    except subprocess.TimeoutExpired:
        return json.dumps(
            {
                "action": "answer",
                "target": "Timeout aguardando Ollama. Tente novamente.",
                "params": {},
                "reason": "timeout",
            }
        )
    except Exception as e:
        return json.dumps(
            {"action": "answer", "target": str(e), "params": {}, "reason": "error"}
        )


# ── Vision ────────────────────────────────────────────────────────────────────
def analyze_image_gpt(
    image_path: str,
    question: str = "O que está visível nesta tela?",
) -> str:
    if not use_gpt():
        return "⚠ Análise visual requer internet e OPENAI_API_KEY."
    try:
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        resp = _client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": question},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64}"},
                        },
                    ],
                }
            ],
            max_tokens=1000,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"Erro na análise visual: {e}"


# ── Parser JSON (legado — mantido para compatibilidade) ───────────────────────
def parse_action(raw: str) -> dict:
    default = {
        "action": "answer",
        "target": str(raw).strip() or "Como posso ajudar?",
        "params": {},
        "reason": "parse_fallback",
    }

    if not raw or not str(raw).strip():
        return default

    try:
        d = json.loads(raw)
        return _clean(d)
    except Exception:
        pass

    s, e = raw.find("{"), raw.rfind("}") + 1
    if s != -1 and e > s:
        try:
            d = json.loads(raw[s:e])
            return _clean(d)
        except Exception:
            pass

    log.warning("JSON inválido — fallback. Raw: %.120s", raw)
    return default


def _clean(d: dict) -> dict:
    d.setdefault("action", "answer")
    d.setdefault("target", "")
    d.setdefault("params", {})
    d.setdefault("reason", "")
    if not isinstance(d["params"], dict):
        d["params"] = {}
    if not d["target"]:
        d["target"] = d.get("reason") or "Como posso ajudar?"
    return d


# ── Geração de código ─────────────────────────────────────────────────────────
def generate_code(description: str, lang: str = "python") -> str:
    lang_name = {
        "python": "Python",
        "cpp": "C++",
        "js": "JavaScript",
    }.get(lang, "Python")
    prompt = (
        f"Escreva um programa COMPLETO e FUNCIONAL em {lang_name} para: {description}\n"
        "Requisitos: executável, tratamento de erros, comentários em português.\n"
        "Retorne APENAS o código. Sem markdown. Sem blocos ```. Sem texto extra."
    )
    try:
        if use_ollama():
            log.info("Gerando codigo com Ollama [%s]", OLLAMA_MODEL)
            code = _ask_ollama([{"role": "user", "content": prompt}], max_tokens=3000)["content"]
        elif use_gpt():
            log.info("▶ Gerando código com GPT-4o")
            resp = _client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=3000,
            )
            code = resp.choices[0].message.content or ""
        else:
            raise RuntimeError("GPT não disponível.")
    except Exception as e:
        log.warning("GPT código falhou (%s) → Llama", e)
        raw = _call_llama(prompt)
        code = parse_action(raw).get("target", raw)

    code = re.sub(r"^```[a-zA-Z0-9]*\n?", "", code.strip())
    code = re.sub(r"\n?```$", "", code.strip())
    return code.strip()


def smart_filename(description: str, lang: str = "python") -> str:
    ext = {"python": ".py", "cpp": ".cpp", "js": ".js"}.get(lang, ".py")
    stop = {
        "um", "uma", "que", "para", "com", "de", "do", "da", "o", "a", "e",
        "fazer", "crie", "criar", "escreva", "programa", "código", "me", "faz",
        "em", "no", "na", "os", "as", "por", "ao", "ou", "ser", "vai",
        "gera", "gere", "faça", "faca",
    }
    words = [
        w
        for w in re.findall(r"[a-zA-Z0-9_]+", description.lower())
        if w not in stop and len(w) > 2
    ][:4]
    name = "_".join(words) or "programa"
    return name[:40] + ext
