"""
main.py — Ponto de Entrada do Jarvis v4.5
──────────────────────────────────────────
Pipeline profissional com tool calling integrado ao action_router:

    user → memória → build messages → GPT-4o + tools
        → execute_action (action_router) → GPT-4o final → resposta

INTEGRAÇÃO v4.5:
- action_router como executor central (substitui tool_executor)
- Suporte a múltiplas tool_calls por turno
- Status callback conectado à UI
- Safety system no action_router
- Módulos avançados priorizados no system prompt do ai.py
"""
from memory_auto import auto_save
from audio_realtime import RealtimeVoice
import logging
import sys
import os
import time
import json
import re
from datetime import datetime

# ── Logging ───────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "jarvis.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("jarvis.main")
log.info("════ Jarvis v4.5 iniciando ════")

# ── Imports internos ──────────────────────────────────────────────────────────
from ai import ask_ai, current_model, use_gpt, use_ollama, AGENT_SYSTEM_PROMPT
from router import classify_local_intent
from memory import (
    recall_memory,
    create_session,
    add_message,
    save_memory,
    remember_fact,
    save_summary,
)
from action_router import execute_action, init_registry, register_status_callback
from tools import TOOLS

# Importa audio com fallback seguro
try:
    from audio import speak, listen_once, start_tts
except ImportError:
    log.warning("⚠ Módulo audio não encontrado — funções de voz desativadas.")
    def speak(text: str) -> None: pass
    def listen_once() -> str: return ""
    def start_tts() -> None: pass

# Importa file_reader com fallback
try:
    from file_reader import read_file
except ImportError:
    log.warning("⚠ file_reader não encontrado.")
    def read_file(path: str, max_chars: int = 14000) -> str:
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                return f.read(max_chars)
        except Exception as e:
            return f"Erro ao ler arquivo: {e}"

# ── Inicializa o registry de actions ─────────────────────────────────────────
init_registry()

_session: str = ""

# Máximo de rounds de tool calling por mensagem (evita loops infinitos)
MAX_TOOL_ROUNDS = 3


def new_session() -> str:
    global _session
    _session = create_session()
    log.info("Nova sessão: %s", _session)
    return _session


def get_or_create_session() -> str:
    global _session
    if not _session:
        _session = create_session()
    return _session


# ── Extração de fatos permanentes ─────────────────────────────────────────────
_FACT_TRIGGERS = [
    "meu nome é",
    "me chamo",
    "eu moro em",
    "eu trabalho com",
    "eu gosto de",
    "eu prefiro",
    "lembre disso",
    "guarde isso",
    "saiba que",
    "minha profissão é",
    "meu objetivo é",
]


def _extract_facts(text: str) -> list:
    low = text.lower().strip()
    return [text.strip()] if any(t in low for t in _FACT_TRIGGERS) else []


# ── Preparação de prompt para arquivo ─────────────────────────────────────────
def _prepare_file_prompt(user_input: str):
    """
    Detecta prefixos de leitura de arquivo e prepara o prompt adequado.
    Retorna (prompt_str, file_path_or_None).
    """
    raw = user_input.strip()
    lower = raw.lower()

    for prefix in (
        "ler arquivo ",
        "resumir arquivo ",
        "analisa arquivo ",
        "analise arquivo ",
        "leia o arquivo ",
        "lê o arquivo ",
    ):
        if lower.startswith(prefix):
            path = raw[len(prefix):].strip().strip('"\'')
            try:
                content = read_file(path, max_chars=14_000)
            except Exception:
                return user_input, None

            prompt = (
                "Analise o arquivo abaixo em português. "
                "Traga: visão geral, tópicos principais, pontos importantes, "
                "problemas detectados se houver, e próximos passos sugeridos.\n\n"
                f"Arquivo: {path}\n\nConteúdo:\n{content}"
            )
            return prompt, path

    return user_input, None


# ── Construção do contexto de mensagens ───────────────────────────────────────
def _build_messages(user_input: str, memory_ctx: str) -> list:
    """
    Constrói o array de mensagens para o GPT-4o.
    Usa AGENT_SYSTEM_PROMPT (de ai.py) que instrui sobre hierarquia de ferramentas.
    """
    system_content = (
        AGENT_SYSTEM_PROMPT
        + "\n\n"
        + f"Contexto do usuário:\n{memory_ctx}\n\n"
        f"Data atual: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    )
    return [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_input},
    ]


# ── Serialização segura de tool_calls para o histórico ───────────────────────
def _build_assistant_tool_msg(content: str, tool_calls: list) -> dict:
    """Monta a mensagem do assistente com tool_calls no formato OpenAI."""
    return {
        "role": "assistant",
        "content": content or "",
        "tool_calls": [
            {
                "id": tc["id"],
                "type": "function",
                "function": {
                    "name": tc["name"],
                    "arguments": (
                        tc["arguments"]
                        if isinstance(tc["arguments"], str)
                        else json.dumps(tc["arguments"], ensure_ascii=False)
                    ),
                },
            }
            for tc in tool_calls
        ],
    }


def _parse_args(raw_arguments) -> dict:
    """Converte argumentos de tool call (string JSON ou dict) para dict."""
    if isinstance(raw_arguments, dict):
        return raw_arguments
    try:
        return json.loads(raw_arguments)
    except (json.JSONDecodeError, TypeError):
        log.warning("Falha ao parsear args: %s", str(raw_arguments)[:100])
        return {}


def _try_parse_action_text(content: str):
    """Fallback: modelos locais as vezes devolvem 'Action={...}' como texto
    em vez de usar tool_calls nativos. Converte isso numa acao executavel."""
    if not content:
        return None
    text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", content)
    m = re.search(r'\{[^{}]*?"action"\s*:\s*"([A-Za-z_]+)"[^{}]*?\}', text, re.DOTALL)
    if not m:
        return None
    name = m.group(1).strip()
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return None
    args = dict(obj.get("params") or {})
    tgt = obj.get("target")
    if tgt:
        if name == "answer":
            args["response"] = tgt
        elif "target" not in args:
            args["target"] = tgt
    return name, args


# ═══════════════════════════════════════════════════════════════════════════════
# PIPELINE CENTRAL
# ═══════════════════════════════════════════════════════════════════════════════

def process(user_input: str) -> str:
    """
    Ponto único de processamento — chamado pela UI e pelo VoiceEngine.

    Fluxo v4.5:
        1. Meta-queries rápidas (modelo, sessão, etc.)
        2. Extração e salvamento de fatos permanentes
        3. Detecção de leitura de arquivo
        4. Recuperação de memória contextual
        5. Build das messages com AGENT_SYSTEM_PROMPT
        6. Loop de tool calling (máx MAX_TOOL_ROUNDS rodadas):
        a. GPT-4o com tools → pode retornar tool_calls
        b. Para cada tool_call → execute_action (action_router)
        c. Adiciona resultado ao histórico
        d. Repete até GPT retornar só texto
        7. Persistência de resultado na memória
        8. Retorna resposta final
    """
    start = time.time()

    sid = get_or_create_session()
    add_message(sid, "user", user_input)
    log.info("─── Entrada [%s]: %s", sid[:20], user_input[:120])
    

    lower = user_input.lower().strip()
    # 🧠 Memória automática (segundo cérebro)
    memory_feedback = auto_save(user_input)

    # ── 1. Meta-queries ───────────────────────────────────────────────────────
    if any(p in lower for p in [
        "qual modelo", "qual gpt", "que modelo",
        "que ia você usa", "qual ia você usa", "modelo de ia",
    ]):
        result = f"Estou usando: **{current_model()}**"
        add_message(sid, "assistant", result)
        return result

    # ── 2. Fatos permanentes ──────────────────────────────────────────────────
    for fact in _extract_facts(user_input):
        remember_fact(fact)
        save_memory(fact, metadata={"kind": "fact"})
        log.info("Fato salvo: %s", fact[:60])

    # ── 3. Leitura de arquivo ─────────────────────────────────────────────────
    prompt = user_input
    file_path = None
    try:
        prompt, file_path = _prepare_file_prompt(user_input)
        if file_path:
            log.info("Modo leitura de arquivo: %s", file_path)
    except Exception as e:
        log.warning("Erro ao preparar prompt de arquivo: %s", e)

    # ---- Roteador local (comandos diretos, ZERO tokens) ----
    local_intent = classify_local_intent(user_input)
    if local_intent:
        action = local_intent.get("action")
        arg_map = {
            "open_app": ("app_name", "target"),
            "open_url": ("url", "target"),
            "open_folder": ("folder", "target"),
            "web_search": ("query", "target"),
            "run_code": ("filepath", "target"),
            "read_file": ("filepath", "target"),
            "system_info": ("target", "target"),
            "screenshot": ("mode", "target"),
            "create_code": ("description", "target"),
            "type_text": ("text", "target"),
            "click": ("x", "target"),
        }
        if action in arg_map:
            arg_key, _ = arg_map[action]
            args = dict(local_intent.get("params") or {})
            args[arg_key] = local_intent.get("target", "")
            try:
                tool_result = execute_action(action, args)
            except Exception as e:
                tool_result = f"Erro ao executar {action}: {e}"
            log.info("Router local: %s -> %s", action, str(args)[:100])
            add_message(sid, "assistant", tool_result)
            _persist(sid, user_input, f"LOCAL[{action}]", tool_result, file_path)
            return tool_result

    # ── 4. Memória contextual ─────────────────────────────────────────────────
    memory_ctx = recall_memory(user_input, n=5)[:2000]

    # ── 5. Build messages ─────────────────────────────────────────────────────
    messages = _build_messages(prompt, memory_ctx)

    # ── Offline fallback ──────────────────────────────────────────────────────
    if not use_ollama() and not use_gpt():
        fallback = (
            "⚠ Modo offline ativado. "
            "Verifique sua conexão com a internet e a variável OPENAI_API_KEY."
        )
        add_message(sid, "assistant", fallback)
        return fallback

    # ── 6. Loop de tool calling ───────────────────────────────────────────────
    response = ""
    tools_used = []

    for round_n in range(1, MAX_TOOL_ROUNDS + 1):
        log.info("── Round %d/%d ──", round_n, MAX_TOOL_ROUNDS)

        try:
            # Na última rodada, não fornece mais tools (força resposta textual)
            active_tools = TOOLS if round_n < MAX_TOOL_ROUNDS else None
            result = ask_ai(messages, tools=active_tools, max_tokens=1500)
        except Exception as e:
            log.error("Erro na chamada GPT (round %d): %s", round_n, e)
            response = f"✗ Erro na IA: {e}"
            break

        if result.get("error"):
            response = f"✗ Erro na IA: {result['error']}"
            break

        tool_calls = result.get("tool_calls")

        # Sem tool_calls → GPT retornou resposta textual final
        if not tool_calls:
            content = result.get("content") or ""
            parsed = _try_parse_action_text(content)
            if parsed:
                name, args = parsed
                log.info("Action-text detectada: %s(%s)", name, str(args)[:120])
                try:
                    tool_result = execute_action(name, args)
                except Exception as e:
                    tool_result = f"Erro ao executar {name}: {e}"
                tools_used.append(name)
                response = str(tool_result)
            else:
                response = content or "✓ Pronto."
            log.info("✓ Resposta textual obtida no round %d", round_n)
            break

        # Tem tool_calls → executa cada uma via action_router
        log.info("Tool calls no round %d: %s", round_n, [tc["name"] for tc in tool_calls])

        # Adiciona mensagem do assistente com tool_calls ao histórico
        messages.append(_build_assistant_tool_msg(
            result.get("content") or "", tool_calls
        ))

        # Executa cada tool call
        for tc in tool_calls:
            tool_name = tc["name"]
            args = _parse_args(tc["arguments"])

            log.info("▶ execute_action: %s(%s)", tool_name, str(args)[:150])
            tool_result = execute_action(tool_name, args)
            log.info("◀ result[%s]: %s", tool_name, str(tool_result)[:200])

            tools_used.append(tool_name)

            # Adiciona resultado da tool ao histórico (formato OpenAI)
            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": str(tool_result),
            })

        # Se a única tool foi "answer", extrai a resposta e para
        if len(tool_calls) == 1 and tool_calls[0]["name"] == "answer":
            args = _parse_args(tool_calls[0]["arguments"])
            response = args.get("response", result.get("content") or "✓ Pronto.")
            log.info("Tool 'answer' — resposta extraída diretamente.")
            break
    else:
        # Esgotou rodadas — pede resposta final sem tools
        log.warning("MAX_TOOL_ROUNDS atingido, forçando resposta final.")
        try:
            final = ask_ai(messages, tools=None, max_tokens=1000)
            response = final.get("content") or "✓ Ações executadas."
        except Exception as e:
            response = f"✓ Ações executadas. (erro ao resumir: {e})"

    # ── 7. Persistência ───────────────────────────────────────────────────────
    add_message(sid, "assistant", response)
    _persist(sid, user_input, f"GPT-4o[{','.join(tools_used) or 'texto'}]", response, file_path)

    elapsed = time.time() - start
    log.info("═══ Resposta em %.2fs | tools=%s ═══", elapsed, tools_used)
    # 🧠 adiciona feedback da memória na resposta
    if memory_feedback:
        response = response + "\n\n" + memory_feedback
    return response


def _persist(
    sid: str,
    user_input: str,
    executor: str,
    result: str,
    file_path=None,
) -> None:
    entry = (
        f"[{datetime.now().strftime('%d/%m %H:%M')}] "
        f"Usuário: {user_input[:100]} → exec={executor} → {str(result)[:100]}"
    )
    save_memory(entry, metadata={"kind": "chat", "executor": executor})

    if file_path:
        save_summary(f"Arquivo analisado: {file_path} → {str(result)[:200]}")
    elif len(str(result)) > 60:
        save_summary(f"{user_input[:80]} => {str(result)[:200]}")


# ── Ponto de entrada ──────────────────────────────────────────────────────────
def main():
    from ui import JarvisUI   # 👈 TEM QUE ESTAR AQUI

    USE_REALTIME = False  # OpenAI Realtime desativado: feature online quebrada no modo local (crashava no startup)

    app = JarvisUI(
        process_fn=process,
        speak_fn=speak,
        listen_fn=listen_once,
        new_session_fn=new_session,
    )

    if USE_REALTIME:
        from audio_realtime import RealtimeVoice
        realtime = RealtimeVoice(ui=app)
        realtime.start()

    app.mainloop()


if __name__ == "__main__":
    main()