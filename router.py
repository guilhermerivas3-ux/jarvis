"""
router.py — Roteador de Intenção Local do Jarvis v3
─────────────────────────────────────────────────────
Detecta comandos diretos sem precisar chamar a IA,
deixando a API para casos que realmente exigem raciocínio.

Ordem de prioridade:
  1. Comandos de sistema (screenshot, info)
  2. Leitura de arquivo
  3. Criação de código
  4. URLs / sites rápidos
  5. Abertura de apps
  6. Abertura de pastas
  7. Busca web
  8. pyautogui (digitar, clicar)
  → None se não reconhecido (vai para a IA)
"""

import re
from typing import Optional, Dict, Any

Intent = Optional[Dict[str, Any]]


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

def _has(msg: str, *words) -> bool:
    return any(w in msg for w in words)

def _starts(msg: str, *prefixes) -> bool:
    return any(msg.startswith(p) for p in prefixes)

def _intent(action: str, target: str = "", params: dict = None) -> Intent:
    return {"action": action, "target": target, "params": params or {}}


# ═══════════════════════════════════════════════════════════════════════════════
# TABELAS
# ═══════════════════════════════════════════════════════════════════════════════

QUICK_URLS: Dict[str, str] = {
    "youtube":    "https://youtube.com",
    "google":     "https://google.com",
    "gmail":      "https://mail.google.com",
    "drive":      "https://drive.google.com",
    "github":     "https://github.com",
    "netflix":    "https://netflix.com",
    "prime":      "https://primevideo.com",
    "twitch":     "https://twitch.tv",
    "reddit":     "https://reddit.com",
    "linkedin":   "https://linkedin.com",
    "fiverr":     "https://fiverr.com",
    "chatgpt":    "https://chat.openai.com",
    "claude":     "https://claude.ai",
    "stackoverflow": "https://stackoverflow.com",
}

APP_ALIASES: Dict[str, str] = {
    "spotify":            "spotify",
    "discord":            "discord",
    "telegram":           "telegram",
    "steam":              "steam",
    "chrome":             "chrome",
    "google chrome":      "chrome",
    "firefox":            "firefox",
    "opera":              "opera",
    "edge":               "edge",
    "microsoft edge":     "edge",
    "vscode":             "vscode",
    "vs code":            "vscode",
    "visual studio code": "vscode",
    "visual studio":      "vscode",
    "code":               "code",
    "bloco de notas":     "notepad",
    "notepad":            "notepad",
    "calculadora":        "calculadora",
    "calc":               "calculadora",
    "paint":              "paint",
    "explorador":         "explorer",
    "explorer":           "explorer",
    "powershell":         "powershell",
    "cmd":                "cmd",
    "terminal":           "terminal",
    "obs":                "obs",
    "vlc":                "vlc",
    "word":               "word",
    "excel":              "excel",
    "powerpoint":         "powerpoint",
    "whatsapp":           "whatsapp",
}

FOLDER_ALIASES: list = [
    "desktop", "área de trabalho",
    "downloads",
    "documentos", "documents",
    "músicas", "music",
    "imagens", "pictures",
    "vídeos", "videos",
    "projetos", "projects",
]

OPEN_VERBS = {"abre", "abrir", "abra", "mostrar", "mostra", "mostrar"}

LANG_MAP = {
    "python": "python", "py": "python",
    "c++": "cpp", "cpp": "cpp", "c plus plus": "cpp",
    "javascript": "js", "js": "js", "node": "js",
}


# ═══════════════════════════════════════════════════════════════════════════════
# CLASSIFICADOR PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

def classify_local_intent(text: str) -> Intent:
    if not text or not text.strip():
        return None

    raw = text.strip()
    msg = raw.lower()

    # ── 1. Screenshot / visão / OCR ──────────────────────────────────────────
    if _has(msg, "tira um print", "captura a tela", "screenshot"):
        return _intent("screenshot", "capture")

    if _has(msg, "o que tem na tela", "analisa a tela", "analise a tela",
            "o que está na tela", "descreve a tela"):
        return _intent("screenshot", "analyze",
                       {"question": "O que está visível na tela? Resuma o que está acontecendo."})

    if _has(msg, "lê a tela", "le a tela", "leia a tela", "ocr da tela", "texto da tela"):
        return _intent("screenshot", "ocr")

    # ── 2. Info do sistema ────────────────────────────────────────────────────
    if _has(msg, "info do sistema", "informações do sistema", "status do sistema",
            "info sistema", "diagnóstico"):
        return _intent("system_info", "all")

    if "uso da cpu" in msg or "uso de cpu" in msg:
        return _intent("system_info", "cpu")

    if "uso da ram" in msg or "uso de memória" in msg or "memória ram" in msg:
        return _intent("system_info", "mem")

    if "espaço em disco" in msg or "uso do disco" in msg:
        return _intent("system_info", "disk")

    # ── 3. Leitura de arquivo ─────────────────────────────────────────────────
    for prefix in ("ler arquivo ", "resumir arquivo ", "analisa arquivo ",
                   "analise arquivo ", "leia o arquivo ", "lê o arquivo "):
        if msg.startswith(prefix):
            path = raw[len(prefix):].strip().strip('"\'')
            return _intent("read_file", path)

    # ── 4. Executar arquivo ───────────────────────────────────────────────────
    for prefix in ("executar ", "execute ", "rodar ", "rode ", "run "):
        if msg.startswith(prefix):
            path = raw[len(prefix):].strip().strip('"\'')
            if "." in path:
                return _intent("run_code", path)

    # ── 5. Criar código ───────────────────────────────────────────────────────
    create_kw = [
        "crie um código", "cria um código",
        "crie um programa", "cria um programa",
        "escreva um código", "escreva um programa",
        "gera um código", "gere um código",
        "faz um programa", "faça um programa",
        "criar código", "criar programa",
    ]
    if any(k in msg for k in create_kw):
        lang = _detect_lang(msg)
        editor = _detect_editor(msg)
        run_after = _has(msg, "execute", "executa", "rode", "roda", "e execute", "e rode")
        return _intent("create_code", raw, {"lang": lang, "editor": editor, "run_after": run_after})

    # ── 6. URLs e sites rápidos ───────────────────────────────────────────────
    open_verbs_present = any(v in msg.split() for v in OPEN_VERBS)

    if open_verbs_present or _has(msg, "ir para", "entrar no", "entrar em"):
        # Detecta browser específico
        browser = "default"
        for b in ("opera", "chrome", "firefox", "edge"):
            if f"no {b}" in msg or f"pelo {b}" in msg or f"com {b}" in msg:
                browser = b
                break

        for site, url in QUICK_URLS.items():
            if site in msg:
                return _intent("open_url", url, {"browser": browser})

    # ── 7. Abertura de apps ───────────────────────────────────────────────────
    if open_verbs_present:
        # Verifica nomes compostos primeiro (evita match parcial)
        for alias in sorted(APP_ALIASES.keys(), key=len, reverse=True):
            if alias in msg:
                return _intent("open_app", APP_ALIASES[alias])

    # ── 8. Abertura de pastas ─────────────────────────────────────────────────
    if open_verbs_present or _has(msg, "mostrar", "mostra"):
        for alias in FOLDER_ALIASES:
            if alias in msg:
                return _intent("open_folder", alias)

    # ── 9. Busca web ──────────────────────────────────────────────────────────
    for prefix in ("pesquise sobre ", "pesquisa sobre ", "busca sobre ",
                   "busque sobre ", "procura sobre ", "procure sobre "):
        if msg.startswith(prefix):
            query = raw[len(prefix):].strip()
            return _intent("web_search", query)

    if msg.startswith("pesquisar "):
        query = raw[len("pesquisar "):].strip()
        return _intent("web_search", query)

    # ── 10. Digitar texto ─────────────────────────────────────────────────────
    m = re.match(r"^(digite|escreva|digita|type)\s+(.+)$", raw, re.IGNORECASE)
    if m:
        return _intent("type_text", m.group(2))

    # ── 11. Clique ────────────────────────────────────────────────────────────
    m = re.search(r"clique(?: em)?\s+(\d+)\s*[,:x ]\s*(\d+)", msg)
    if m:
        return _intent("click", "", {"x": int(m.group(1)), "y": int(m.group(2))})

    # ── Nenhuma regra → IA ────────────────────────────────────────────────────
    return None


# ═══════════════════════════════════════════════════════════════════════════════
# AUXILIARES
# ═══════════════════════════════════════════════════════════════════════════════

def _detect_lang(msg: str) -> str:
    for kw, lang in LANG_MAP.items():
        if kw in msg:
            return lang
    return "python"


def _detect_editor(msg: str) -> str:
    if _has(msg, "vscode", "vs code", "visual studio code", "visual studio"):
        return "vscode"
    if _has(msg, "dev c++", "devcpp"):
        return "devcpp"
    return ""
