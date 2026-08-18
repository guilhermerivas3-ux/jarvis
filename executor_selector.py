import re
import logging
from typing import Optional

log = logging.getLogger("jarvis.executor_selector")

# ── Tipos ─────────────────────────────────────────────
LOCAL  = "LOCAL"
GPT    = "GPT"
N8N    = "N8N"
HYBRID = "HYBRID"

# ── Regex de verbos ───────────────────────────────────
_ACTION_VERBS = re.compile(
    r"\b(abre|cria|faz|executa|busca|analisa|resume|manda|gera|lê)\b",
    re.IGNORECASE
)

# ══════════════════════════════════════════════════════
# FUNÇÃO PRINCIPAL
# ══════════════════════════════════════════════════════

def select_executor(
    user_input: str,
    memory_ctx: str = "",
    router_result: Optional[dict] = None,
) -> dict:

    msg = user_input.lower().strip()

    # 🔥 1. PRIORIDADE MÁXIMA: HYBRID (sequência)
    if any(k in msg for k in [" e depois ", " depois ", " então ", " em seguida "]):
        return {
            "type": HYBRID,
            "reason": "Detectada sequência de múltiplas ações",
            "confidence": 0.95,
            "steps": [
                {
                    "executor": LOCAL,
                    "action": "open_app_or_url",
                    "description": "Abrir aplicativo"
                },
                {
                    "executor": GPT,
                    "action": "explain",
                    "description": "Explicação"
                }
            ]
        }

    # 🔥 2. PRIORIDADE: ROUTER LOCAL
    if router_result is not None:
        action = router_result.get("action", "")

        if action in {
            "open_app", "open_url", "open_folder",
            "screenshot", "system_info", "type_text",
            "click", "run_code", "read_file"
        }:
            return {
                "type": LOCAL,
                "reason": f"Router detectou ação local: {action}",
                "confidence": 0.97,
                "steps": [],
            }

    # 🔥 3. SCORING
    scores = {LOCAL: 0, GPT: 0, N8N: 0, HYBRID: 0}

    # LOCAL
    if any(k in msg for k in ["abre", "abrir", "inicia"]):
        scores[LOCAL] += 3

    if any(k in msg for k in ["spotify", "discord", "chrome", "edge"]):
        scores[LOCAL] += 4

    # GPT
    if any(k in msg for k in ["explica", "o que é", "como", "por que"]):
        scores[GPT] += 4

    # N8N
    if any(k in msg for k in ["agenda", "automatiza", "workflow"]):
        scores[N8N] += 4

    # HYBRID por verbos
    verbs = len(_ACTION_VERBS.findall(msg))
    if verbs >= 2:
        scores[HYBRID] += 3

    # Memória influencia GPT
    if memory_ctx and len(memory_ctx) > 50:
        scores[GPT] += 1

    # Decide vencedor
    winner = max(scores, key=scores.get)
    total = sum(scores.values()) or 1
    confidence = round(scores[winner] / total, 2)

    if confidence < 0.3:
        winner = GPT
        confidence = 0.5

    return {
        "type": winner,
        "reason": "Decisão baseada em análise de intenção",
        "confidence": confidence,
        "steps": [],
    }

# ══════════════════════════════════════════════════════
# LOG
# ══════════════════════════════════════════════════════

def decision_summary(decision: dict) -> str:
    return f"[{decision.get('type')}] {decision.get('confidence')*100:.0f}%"