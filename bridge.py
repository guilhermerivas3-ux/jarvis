"""
bridge.py - Ponte Jarvis Desktop <-> OpenClaw (Cerebro)

O desktop (maos) delega raciocinio pesado para o nucleo central OpenClaw
(cerebro) via CLI `openclaw agent`. A sessao e fixa (jarvis-desktop),
entao o contexto acumula como em uma conversa normal - mesmo custo de tokens.
"""
import subprocess
import json
import logging
import os
import shutil

log = logging.getLogger("jarvis.bridge")

AGENT_ID = "jarvis"
# Sessao onde o cerebro recebe as delegacoes.
# Por padrao aponta para a sessao atual do OpenClaw (esta conversa).
# Sobrescreva com a env JARVIS_BRIDGE_SESSION se quiser outra sessao.
SESSION_ID = os.getenv("JARVIS_BRIDGE_SESSION", "dde020f1-808e-4126-990f-fa2c3a3e2c5a")
DEFAULT_TIMEOUT = 300


def _find_openclaw() -> list:
    """Retorna a base do comando para invocar o CLI openclaw."""
    exe = shutil.which("openclaw")
    if exe:
        return [exe]
    npm_mjs = os.path.expandvars(
        r"%APPDATA%\npm\node_modules\openclaw\openclaw.mjs"
    )
    if os.path.exists(npm_mjs):
        return ["node", npm_mjs]
    return ["openclaw"]


def _parse_response(out: str) -> str:
    """Extrai o texto da resposta do JSON do openclaw agent."""
    if not out or not out.strip():
        return "Cerebro sem resposta."
    try:
        data = json.loads(out)
    except Exception:
        return out.strip()

    try:
        payloads = data.get("result", {}).get("payloads", [])
        if payloads:
            text = payloads[0].get("text", "")
            if text:
                return text.strip()
    except Exception:
        pass

    if data.get("status") == "error":
        return "Erro no cerebro: %s" % (data.get("result") or data.get("summary") or "desconhecido")
    return out.strip()


def ask_brain(question: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    """
    Envia a pergunta para o cerebro (OpenClaw) e retorna a resposta em texto.
    Nunca lanca excecao - sempre retorna uma string.
    """
    cmd = _find_openclaw() + [
        "agent",
        "--agent", AGENT_ID,
        "--session-id", SESSION_ID,
        "-m", question,
        "--json",
        "--timeout", str(timeout),
    ]
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=timeout + 30,
        )
        if r.stdout and r.stdout.strip():
            return _parse_response(r.stdout)
        if r.stderr and r.stderr.strip():
            return "Cerebro indisponivel: %s" % r.stderr.strip()[:200]
        return "Cerebro sem resposta."
    except FileNotFoundError:
        return "openclaw nao encontrado no PATH. O nucleo central esta instalado?"
    except subprocess.TimeoutExpired:
        return "Timeout aguardando o cerebro. Tente novamente."
    except Exception as e:
        return "Erro no bridge: %s" % e


def brain_status() -> str:
    """Retorna status curto do cerebro (para a UI)."""
    try:
        r = subprocess.run(
            _find_openclaw() + ["status"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=30,
        )
        return "ONLINE" if r.returncode == 0 else "OFFLINE"
    except Exception:
        return "OFFLINE"
