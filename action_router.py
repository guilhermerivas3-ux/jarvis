"""
action_router.py — Modular Action System do Jarvis v4.5
────────────────────────────────────────────────────────
Converte o sistema de tools em actions modulares executáveis.
Cada action é um módulo independente que pode ser chamado pelo pipeline.

INTEGRAÇÃO v4.5:
- Safety system: bloqueia comandos shell perigosos
- Priorização de módulos avançados (browser_control, computer_control, code_helper)
- Callback de status para a UI (execução em andamento)
- Logging completo de cada execução
"""

import json
import logging
import re
from typing import Any, Dict, Callable, Optional
from obsidian_tools import create_note, read_note
from bridge import ask_brain

# Imports dos módulos de ação
from automation import (
    open_app, open_url, open_folder, web_search,
    create_code_file, run_code, handle_screenshot,
    system_info, type_text, click, read_file_summary,
    run_shell_command, create_file, edit_file,
    explain_code, create_project,
)
from browser_control import browser_control
from computer_control import computer_control
from code_helper import code_helper

log = logging.getLogger("jarvis.action_router")

# ═══════════════════════════════════════════════════════════════════════════════
# SAFETY SYSTEM — Bloqueio de comandos perigosos
# ═══════════════════════════════════════════════════════════════════════════════

# Padrões de comandos shell que são bloqueados por segurança
_DANGEROUS_SHELL_PATTERNS = [
    r"\brm\s+-rf\b",
    r"\brmdir\s+/[sS]\b",
    r"\bdel\s+/[fFsS]\b",
    r"\bformat\s+[a-zA-Z]:\b",
    r"\brd\s+/[sS]\b",
    r"\bsudo\s+rm\b",
    r"\bchmod\s+777\b",
    r"\b:\(\)\s*\{",               # fork bomb
    r"\bdd\s+if=.*of=/dev/",
    r"\bshutdown\b",
    r"\breboot\b",
    r"\bpoweroff\b",
    r"\bkillall\b",
    r"\btaskkill\s+/[fF]\b",
    r"\bnetsh\s+firewall\b",
    r"\breg\s+delete\b",
    r"\bregistry\b.*delete\b",
    r"\bsfc\s+/scannow\b",         # system file checker (pode ser abusado)
    r"\bwmic\b.*delete\b",
    r">\s*/dev/(sd[a-z]|hd[a-z])", # escrita direta em disco
    r"\bcurl\b.*\|\s*(ba)?sh\b",   # pipe curl → shell
    r"\bwget\b.*\|\s*(ba)?sh\b",
    r"Invoke-Expression\s+.*Download",  # powershell dropper
    r"iex\s+\(",
]

_DANGEROUS_SHELL_RE = [re.compile(p, re.IGNORECASE) for p in _DANGEROUS_SHELL_PATTERNS]

# Ferramentas cujo uso de shell precisa de checagem
_SHELL_TOOLS = {"run_shell_command"}

# Status callback global (registrado pela UI)
_status_callback: Optional[Callable[[str], None]] = None


def register_status_callback(fn: Callable[[str], None]) -> None:
    """Permite à UI registrar um callback para receber updates de status durante execução."""
    global _status_callback
    _status_callback = fn


def _notify_status(msg: str) -> None:
    if _status_callback:
        try:
            _status_callback(msg)
        except Exception:
            pass


def _check_safety(name: str, arguments: dict) -> Optional[str]:
    """
    Valida segurança antes de executar uma action.
    Retorna string de erro se bloqueada, None se segura.
    """
    if name not in _SHELL_TOOLS:
        return None

    command = arguments.get("command", "")
    if not command:
        return None

    for pattern in _DANGEROUS_SHELL_RE:
        if pattern.search(command):
            log.warning("⚠ SEGURANÇA: Comando bloqueado [%s]: %s", name, command[:120])
            return (
                f"🔒 Comando bloqueado por segurança.\n"
                f"O comando contém operações potencialmente destrutivas e foi recusado.\n"
                f"Comando tentado: `{command[:100]}`"
            )

    return None


# ═══════════════════════════════════════════════════════════════════════════════
# REGISTRY DE ACTIONS
# ═══════════════════════════════════════════════════════════════════════════════

_ACTION_REGISTRY: Dict[str, Callable] = {}


def register_action(name: str, fn: Callable) -> None:
    """Registra uma action no sistema."""
    _ACTION_REGISTRY[name] = fn
    log.debug("Action registrada: %s", name)


def get_action(name: str) -> Callable | None:
    """Retorna a função de uma action pelo nome."""
    return _ACTION_REGISTRY.get(name)


def list_actions() -> list[str]:
    """Lista todas as actions disponíveis."""
    return list(_ACTION_REGISTRY.keys())


# ═══════════════════════════════════════════════════════════════════════════════
# WRAPPERS — Módulos Básicos (automation.py)
# ═══════════════════════════════════════════════════════════════════════════════

def _wrap_open_app(args: dict) -> str:
    return open_app(args.get("app_name", ""))

def _wrap_open_url(args: dict) -> str:
    return open_url(args.get("url", ""), {"browser": args.get("browser", "default")})

def _wrap_open_folder(args: dict) -> str:
    folder = args.get("folder") or args.get("target") or args.get("path") or ""
    return open_folder(folder)

def _wrap_web_search(args: dict) -> str:
    return web_search(args.get("query", ""))

def _wrap_create_code(args: dict) -> str:
    return create_code_file(
        args.get("description", ""),
        {
            "lang": args.get("lang", "python"),
            "editor": args.get("editor", ""),
            "run_after": args.get("run_after", False),
        },
    )

def _wrap_run_code(args: dict) -> str:
    return run_code(args.get("filepath", ""))

def _wrap_screenshot(args: dict) -> str:
    return handle_screenshot(
        args.get("mode", "capture"),
        {"question": args.get("question", "")},
    )

def _wrap_system_info(args: dict) -> str:
    return system_info(args.get("target", "all"))

def _wrap_type_text(args: dict) -> str:
    return type_text(args.get("text", ""))

def _wrap_click(args: dict) -> str:
    return click("", {"x": args.get("x", 0), "y": args.get("y", 0)})

def _wrap_read_file(args: dict) -> str:
    return read_file_summary(args.get("filepath", ""))

def _wrap_run_shell(args: dict) -> str:
    return run_shell_command(args.get("command", ""))

def _wrap_create_file(args: dict) -> str:
    return create_file(args.get("filepath", ""), {"content": args.get("content", "")})

def _wrap_edit_file(args: dict) -> str:
    return edit_file(
        args.get("filepath", ""),
        {
            "old_text": args.get("old_text", ""),
            "new_text": args.get("new_text", ""),
        },
    )

def _wrap_explain_code(args: dict) -> str:
    return explain_code(args.get("code", ""))

def _wrap_create_project(args: dict) -> str:
    return create_project(args.get("name", ""), {"files": args.get("files", {})})


# ═══════════════════════════════════════════════════════════════════════════════
# WRAPPERS — Módulos Avançados (preferência do GPT)
# ═══════════════════════════════════════════════════════════════════════════════

def _wrap_browser_control(args: dict) -> str:
    _notify_status(f"◈ Navegador: {args.get('action', '?')}…")
    return browser_control(args)

def _wrap_computer_control(args: dict) -> str:
    _notify_status(f"◈ Computador: {args.get('action', '?')}…")
    return computer_control(args)

def _wrap_code_helper(args: dict) -> str:
    action = args.get("action", "auto")
    _notify_status(f"◈ Código [{action}]: {args.get('description', '')[:40]}…")
    return code_helper(args)

def _wrap_answer(args: dict) -> str:
    """Resposta direta sem ação — retorna o campo 'response'."""
    return args.get("response", "")


# ═══════════════════════════════════════════════════════════════════════════════
# INICIALIZAÇÃO DO REGISTRY
# ═══════════════════════════════════════════════════════════════════════════════

def init_registry() -> None:
    """Inicializa todas as actions disponíveis."""

    # ── Resposta direta ────────────────────────────────────────────────────────
    register_action("answer", _wrap_answer)

    # ── Básicas (automation.py) ────────────────────────────────────────────────
    register_action("open_app", _wrap_open_app)
    register_action("open_url", _wrap_open_url)
    register_action("open_folder", _wrap_open_folder)
    register_action("web_search", _wrap_web_search)
    register_action("create_code", _wrap_create_code)
    register_action("run_code", _wrap_run_code)
    register_action("screenshot", _wrap_screenshot)
    register_action("system_info", _wrap_system_info)
    register_action("type_text", _wrap_type_text)
    register_action("click", _wrap_click)
    register_action("read_file", _wrap_read_file)
    register_action("run_shell_command", _wrap_run_shell)
    register_action("create_file", _wrap_create_file)
    register_action("edit_file", _wrap_edit_file)
    register_action("explain_code", _wrap_explain_code)
    register_action("create_project", _wrap_create_project)

    # ── Avançadas (módulos novos — prioridade GPT) ─────────────────────────────
    register_action("browser_control", _wrap_browser_control)
    register_action("computer_control", _wrap_computer_control)
    register_action("code_helper", _wrap_code_helper)
    register_action("create_note", create_note)
    register_action("read_note", read_note)

    # Bridge: delega raciocinio pesado para o cerebro (OpenClaw)
    register_action("ask_jarvis", _wrap_ask_jarvis)

    log.info("✓ Action registry inicializado com %d actions", len(_ACTION_REGISTRY))


# ═══════════════════════════════════════════════════════════════════════════════
# EXECUTOR CENTRAL
# ═══════════════════════════════════════════════════════════════════════════════


def _wrap_ask_jarvis(args: dict) -> str:
    """Delega a pergunta para o cerebro (OpenClaw via bridge)."""
    question = args.get("question") or args.get("text") or ""
    if not question:
        return "Informe a pergunta no campo 'question'."
    return ask_brain(question)


def execute_action(name: str, arguments: dict) -> str:
    """
    Executa uma action pelo nome com os argumentos fornecidos.
    • Aplica safety check antes da execução
    • Notifica a UI do status
    • Sempre retorna uma string (sucesso ou erro formatado)
    """
    if not _ACTION_REGISTRY:
        init_registry()

    log.info("▶ Action: %s | args: %s", name, str(arguments)[:200])

    # ── Safety check ───────────────────────────────────────────────────────────
    safety_error = _check_safety(name, arguments)
    if safety_error:
        return safety_error

    # ── Notifica UI ────────────────────────────────────────────────────────────
    _notify_status(f"◈ Executando: {name}…")

    fn = get_action(name)
    if not fn:
        available = ", ".join(list_actions()[:12])
        return (
            f"✗ Action '{name}' não encontrada.\n"
            f"Actions disponíveis: {available}…"
        )

    try:
        result = fn(arguments)
        log.info("✓ Action %s → %s", name, str(result)[:120])
        return str(result)
    except Exception as e:
        log.exception("Erro ao executar action %s", name)
        return f"✗ Erro na action '{name}': {e}"


def execute_tool_legacy(name: str, arguments: dict) -> str:
    """Compatibilidade retroativa com tool_executor.py antigo."""
    return execute_action(name, arguments)


# ── Alias usado por main.py ────────────────────────────────────────────────────
execute_tool = execute_action
