"""
api_client.py — Cliente N8N do Jarvis v3.5
───────────────────────────────────────────
Responsável pela comunicação com workflows N8N via webhook.

Funcionamento:
    1. Envia POST para o webhook configurado
    2. Payload: { "message": input, "context": memória, "session": id }
    3. Recebe JSON de resposta
    4. Valida e retorna o resultado
    5. Em falha: retorna fallback seguro (nunca quebra o pipeline)

Configuração:
    Defina a variável de ambiente N8N_WEBHOOK_URL para ativar.
    Ex: set N8N_WEBHOOK_URL=https://seu-n8n.com/webhook/jarvis

    Se não configurada, o executor N8N retorna aviso e
    o sistema faz fallback automático para GPT.
"""

import os
import json
import logging
import time
from typing import Optional

log = logging.getLogger("jarvis.api_client")

# ── Configuração ──────────────────────────────────────────────────────────────
N8N_WEBHOOK_URL  = os.environ.get("N8N_WEBHOOK_URL", "").strip()
N8N_TIMEOUT      = int(os.environ.get("N8N_TIMEOUT", "15"))     # segundos
N8N_MAX_RETRIES  = int(os.environ.get("N8N_MAX_RETRIES", "2"))
N8N_API_KEY      = os.environ.get("N8N_API_KEY", "").strip()    # opcional


def is_configured() -> bool:
    """Retorna True se o N8N está configurado e acessível."""
    return bool(N8N_WEBHOOK_URL)


def call_n8n(
    message: str,
    memory_ctx: str = "",
    session_id: str = "",
    extra: Optional[dict] = None,
) -> str:
    """
    Envia o comando para o N8N e retorna a resposta processada.

    Retorna sempre uma string — nunca lança exceção.
    Em falha: retorna string de erro para o pipeline fazer fallback.
    """
    if not is_configured():
        log.warning("N8N_WEBHOOK_URL não configurada — N8N indisponível.")
        return "__N8N_NOT_CONFIGURED__"

    payload = {
        "message":  message,
        "context":  memory_ctx[:2000] if memory_ctx else "",
        "session":  session_id or "default",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    if extra:
        payload.update(extra)

    headers = {"Content-Type": "application/json"}
    if N8N_API_KEY:
        headers["Authorization"] = f"Bearer {N8N_API_KEY}"

    last_error = ""
    for attempt in range(1, N8N_MAX_RETRIES + 1):
        try:
            import requests
            log.info("N8N chamada (tentativa %d/%d): %s", attempt, N8N_MAX_RETRIES, message[:60])

            resp = requests.post(
                N8N_WEBHOOK_URL,
                json=payload,
                headers=headers,
                timeout=N8N_TIMEOUT,
            )
            resp.raise_for_status()

            result = _parse_response(resp)
            if result:
                log.info("N8N resposta OK: %s", result[:80])
                return result

            log.warning("N8N retornou resposta vazia ou inválida.")
            return "__N8N_EMPTY_RESPONSE__"

        except requests.exceptions.ConnectionError as e:
            last_error = f"Sem conexão com N8N: {e}"
            log.warning("N8N conexão falhou (tentativa %d): %s", attempt, e)
        except requests.exceptions.Timeout:
            last_error = f"N8N timeout após {N8N_TIMEOUT}s"
            log.warning("N8N timeout (tentativa %d)", attempt)
        except requests.exceptions.HTTPError as e:
            last_error = f"N8N HTTP erro {e.response.status_code}: {e}"
            log.error("N8N HTTP erro: %s", e)
            break  # não tenta de novo em erro HTTP (4xx/5xx)
        except Exception as e:
            last_error = str(e)
            log.error("N8N erro inesperado: %s", e)
            break

        if attempt < N8N_MAX_RETRIES:
            time.sleep(1.5 * attempt)   # backoff simples

    log.error("N8N falhou após %d tentativas: %s", N8N_MAX_RETRIES, last_error)
    return "__N8N_ERROR__|" + str(last_error)


def _parse_response(resp) -> str:
    """
    Extrai o texto da resposta do N8N.
    Suporta múltiplos formatos de payload:
        { "response": "..." }
        { "message": "..." }
        { "result": "..." }
        { "output": "..." }
        "string pura"
    """
    try:
        content_type = resp.headers.get("Content-Type", "")

        if "application/json" in content_type:
            data = resp.json()

            if isinstance(data, str):
                return data.strip()

            if isinstance(data, dict):
                for key in ("response", "message", "result", "output", "text", "answer"):
                    if key in data and data[key]:
                        return str(data[key]).strip()

                # Se não achou campo conhecido, serializa o dict inteiro
                return json.dumps(data, ensure_ascii=False)

            if isinstance(data, list) and data:
                first = data[0]
                if isinstance(first, dict):
                    for key in ("response", "message", "result", "output"):
                        if key in first:
                            return str(first[key]).strip()
                return str(first)

        else:
            # Resposta em texto puro
            text = resp.text.strip()
            if text:
                return text

    except Exception as e:
        log.warning("Erro ao parsear resposta N8N: %s", e)

    return ""


# ── Utilitários ───────────────────────────────────────────────────────────────

def n8n_status() -> str:
    """Retorna string com status atual do N8N."""
    if not is_configured():
        return "N8N: não configurado (defina N8N_WEBHOOK_URL)"
    return f"N8N: configurado em {N8N_WEBHOOK_URL[:50]}…"


def is_n8n_error(response: str) -> bool:
    """Verifica se a resposta é um código de erro interno."""
    return isinstance(response, str) and response.startswith("__N8N_")
