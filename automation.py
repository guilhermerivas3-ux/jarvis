import os
import sys
import logging
import platform
import subprocess
import webbrowser
import shutil
from datetime import datetime
from typing import Optional

from file_reader import read_file

log = logging.getLogger("jarvis.automation")

HOME = os.path.expanduser("~")
PROJECTS_DIR = os.path.join(HOME, "Desktop", "jarvis_projects")

VSCODE_PATHS = [
    os.path.join(HOME, "AppData", "Local", "Programs", "Microsoft VS Code", "Code.exe"),
    r"C:\Program Files\Microsoft VS Code\Code.exe",
    r"C:\Program Files (x86)\Microsoft VS Code\Code.exe",
]

APP_MAP = {
    "spotify": "spotify",
    "vlc": "vlc",
    "obs": "obs64",
    "chrome": "chrome",
    "firefox": "firefox",
    "opera": "opera",
    "edge": "msedge",
    "vscode": "code",
    "code": "code",
    "notepad": "notepad",
    "bloco de notas": "notepad",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
    "calculadora": "calc",
    "calc": "calc",
    "explorador": "explorer",
    "explorer": "explorer",
    "cmd": "cmd",
    "powershell": "powershell",
    "discord": "discord",
    "telegram": "telegram",
    "steam": "steam",
    "paint": "mspaint",
}

FOLDER_MAP = {
    "desktop": os.path.join(HOME, "Desktop"),
    "área de trabalho": os.path.join(HOME, "Desktop"),
    "downloads": os.path.join(HOME, "Downloads"),
    "documents": os.path.join(HOME, "Documents"),
    "documentos": os.path.join(HOME, "Documents"),
    "music": os.path.join(HOME, "Music"),
    "músicas": os.path.join(HOME, "Music"),
    "pictures": os.path.join(HOME, "Pictures"),
    "imagens": os.path.join(HOME, "Pictures"),
    "videos": os.path.join(HOME, "Videos"),
    "vídeos": os.path.join(HOME, "Videos"),
    "projects": PROJECTS_DIR,
    "projetos": PROJECTS_DIR,
}

BROWSER_PATHS = {
    "opera": [
        os.path.join(HOME, "AppData", "Local", "Programs", "Opera", "launcher.exe"),
        r"C:\Program Files\Opera\launcher.exe",
    ],
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "firefox": [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
        r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
    ],
    "edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
}


def _resolve_vscode() -> Optional[str]:
    cmd = shutil.which("code")
    if cmd:
        return cmd

    for path in VSCODE_PATHS:
        if os.path.exists(path):
            return path

    return None


def _resolve_browser(name: str) -> Optional[str]:
    name = (name or "default").lower().strip()
    if name in ("default", ""):
        return None

    for path in BROWSER_PATHS.get(name, []):
        if os.path.exists(path):
            return path

    return shutil.which(name)


def open_app(target: str, params: dict | None = None) -> str:
    params = params or {}
    browser = params.get("browser", "")
    name = APP_MAP.get(target.lower().strip(), target.strip())

    try:
        if platform.system() == "Windows":
            if os.path.isfile(name):
                os.startfile(name)
            else:
                subprocess.Popen(name, shell=True)
        else:
            subprocess.Popen([name])

        return f"✓ Abrindo {target}..."

    except Exception as e:
        log.warning("App não encontrado, tentando navegador: %s", e)

        try:
            url = f"https://www.{target}.com"
            webbrowser.open(url)
            return f"✓ {target} não encontrado como app, abrindo no navegador..."
        except Exception as e2:
            return f"✗ Não consegui abrir '{target}' nem como app nem no navegador."


def open_url(target: str, params: dict | None = None) -> str:
    params = params or {}
    browser = params.get("browser", "default")
    url = target if target.startswith("http") else "https://" + target

    bpath = _resolve_browser(browser)
    try:
        if bpath:
            subprocess.Popen([bpath, url])
            return f"✓ Abrindo {url} no {browser}"
        webbrowser.open(url)
        return f"✓ Abrindo {url}"
    except Exception as e:
        return f"✗ Erro ao abrir URL: {e}"


def open_folder(target: str, params: dict | None = None) -> str:
    path = FOLDER_MAP.get(target.lower().strip())
    if not path:
        path = os.path.join(HOME, target) if not os.path.isabs(target) else target

    if os.path.isdir(path):
        try:
            if platform.system() == "Windows":
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", path])
            return f"✓ Abrindo pasta: {path}"
        except Exception as e:
            return f"✗ Erro ao abrir pasta: {e}"

    return f"✗ Pasta não encontrada: {path}"


def web_search(query: str, params: dict | None = None) -> str:
    try:
        import requests

        r = requests.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=8,
            headers={"User-Agent": "Jarvis/4.0"},
        )
        data = r.json()

        abstract = data.get("AbstractText", "").strip()
        if abstract:
            return f"🔍 {query}\n\n{abstract[:700]}"

        related = []
        for item in data.get("RelatedTopics", [])[:8]:
            if isinstance(item, dict) and item.get("Text"):
                related.append(item["Text"])

        if related:
            bullets = "\n".join(f"• {x[:180]}" for x in related)
            return f"🔍 {query}\n\n{bullets}"

        webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
        return f"🔍 Não encontrei resumo direto para '{query}', então abri a pesquisa no navegador."

    except Exception as e:
        return f"✗ Erro na busca: {e}"


def take_screenshot() -> Optional[str]:
    try:
        import pyautogui

        os.makedirs(PROJECTS_DIR, exist_ok=True)
        path = os.path.join(
            PROJECTS_DIR,
            f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png",
        )
        pyautogui.screenshot(path)
        return path
    except Exception as e:
        log.warning("Screenshot erro: %s", e)
        return None


def ocr_screen(image_path: str) -> str:
    try:
        import pytesseract
        from PIL import Image

        img = Image.open(image_path)
        text = pytesseract.image_to_string(img, lang="por+eng")
        return text.strip() or "(nenhum texto encontrado)"
    except ImportError:
        return "⚠ pytesseract não instalado."
    except Exception as e:
        return f"Erro OCR: {e}"


def handle_screenshot(target: str, params: dict | None = None) -> str:
    from ai import analyze_image_gpt

    params = params or {}
    path = take_screenshot()
    if not path:
        return "✗ Não foi possível capturar a tela."

    if target == "capture":
        return f"✓ Screenshot salvo em:\n{path}"

    if target == "ocr":
        return f"📄 Texto na tela:\n\n{ocr_screen(path)}"

    question = params.get("question", "O que está visível nesta tela?")
    result = analyze_image_gpt(path, question)
    return f"👁 Análise da tela:\n\n{result}"


def create_code_file(target: str, params: dict | None = None) -> str:
    from ai import generate_code, smart_filename

    params = params or {}
    lang = params.get("lang", "python")
    run_after = params.get("run_after", False)
    editor = params.get("editor", "")

    os.makedirs(PROJECTS_DIR, exist_ok=True)
    subfolder = os.path.join(PROJECTS_DIR, lang)
    os.makedirs(subfolder, exist_ok=True)

    filename = smart_filename(target, lang)
    filepath = os.path.join(subfolder, filename)

    code = generate_code(target, lang)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(code)

    msg = f"✓ Código criado:\n{filepath}\n\nPrévia do código:\n{code[:1200]}"

    if editor == "vscode":
        try:
            vscode_path = _resolve_vscode()
            if vscode_path:
                subprocess.Popen([vscode_path, filepath])
                msg += "\n\n→ Abrindo no Visual Studio Code..."
            else:
                if platform.system() == "Windows":
                    os.startfile(filepath)
                msg += "\n\n⚠ VS Code não encontrado no PATH. Abri o arquivo no app padrão."
        except Exception as e:
            msg += f"\n\n✗ Não consegui abrir no VS Code: {e}"

    if run_after and lang == "python":
        try:
            subprocess.Popen([sys.executable, filepath])
            msg += "\n→ Executando..."
        except Exception as e:
            msg += f"\n✗ Erro ao executar: {e}"

    return msg


def run_code(target: str, params: dict | None = None) -> str:
    if not os.path.isfile(target):
        return f"✗ Arquivo não encontrado: {target}"

    ext = os.path.splitext(target)[1].lower()
    try:
        if ext == ".py":
            subprocess.Popen([sys.executable, target])
            return f"✓ Executando Python: {target}"
        if ext == ".js":
            subprocess.Popen(["node", target])
            return f"✓ Executando Node.js: {target}"
        if platform.system() == "Windows":
            os.startfile(target)
        return f"✓ Abrindo: {target}"
    except Exception as e:
        return f"✗ Erro ao executar: {e}"


def system_info(target: str = "all", params: dict | None = None) -> str:
    lines = []
    t = (target or "all").lower()

    try:
        if t in ("all", "os"):
            lines.append(
                f"Sistema: {platform.system()} {platform.release()} ({platform.machine()})"
            )
            lines.append(f"Python: {platform.python_version()}")
            lines.append(f"Hostname: {platform.node()}")

        if t in ("all", "cpu"):
            lines.append(f"CPU: {platform.processor() or 'N/D'}")
            try:
                import psutil

                lines.append(f"Uso da CPU: {psutil.cpu_percent(interval=0.5)}%")
            except Exception:
                pass

        if t in ("all", "mem"):
            try:
                import psutil

                vm = psutil.virtual_memory()
                lines.append(
                    f"RAM: {vm.used // (1024**2)} MB / {vm.total // (1024**2)} MB ({vm.percent}%)"
                )
            except Exception:
                pass

        if t in ("all", "disk"):
            total, used, free = shutil.disk_usage(HOME)
            lines.append(
                f"Disco: {used // (1024**3)} GB usados / {total // (1024**3)} GB total"
            )
            lines.append(f"Livre: {free // (1024**3)} GB")
    except Exception as e:
        return f"✗ Erro ao coletar info: {e}"

    return "\n".join(lines) if lines else "Nenhuma informação disponível."


def type_text(target: str, params: dict | None = None) -> str:
    try:
        import pyautogui
        import time

        time.sleep(0.8)
        pyautogui.write(str(target), interval=0.04)
        return f"✓ Digitado: {target}"
    except Exception as e:
        return f"✗ Erro ao digitar: {e}"


def click(target: str = "", params: dict | None = None) -> str:
    params = params or {}
    try:
        import pyautogui

        x = int(params.get("x", 0))
        y = int(params.get("y", 0))
        pyautogui.click(x, y)
        return f"✓ Clique em ({x}, {y})"
    except Exception as e:
        return f"✗ Erro ao clicar: {e}"


def read_file_summary(target: str, params: dict | None = None) -> str:
    try:
        content = read_file(target)
        return f"Arquivo lido com sucesso: {target}\n\nPrévia:\n{content[:2000]}"
    except Exception as e:
        return f"✗ Erro ao ler arquivo: {e}"


# ═══════════════════════════════════════════════════════════════════════════════
# NOVAS FERRAMENTAS v4.0 — Shell, Arquivos e Projetos
# ═══════════════════════════════════════════════════════════════════════════════

def run_shell_command(target: str, params: dict | None = None) -> str:
    import subprocess

    try:
        result = subprocess.run(
            target, shell=True, capture_output=True, text=True, timeout=30
        )
        out = result.stdout.strip() or "(sem saída)"
        err = result.stderr.strip()

        if result.returncode != 0:
            return f"✗ Erro (código {result.returncode}):\n{err}\n\nSaída:\n{out}"
        if err:
            return f"✓ Comando executado.\n\nSaída:\n{out}\n\nAvisos:\n{err}"
        return f"✓ Comando executado.\n\nSaída:\n{out[:2000]}"
    except subprocess.TimeoutExpired:
        return "✗ Timeout ao executar comando (30s)."
    except Exception as e:
        return f"✗ Erro ao executar comando: {e}"


def create_file(target: str, params: dict | None = None) -> str:
    params = params or {}
    content = params.get("content", "")
    try:
        directory = os.path.dirname(target)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        return f"✓ Arquivo criado:\n{target}\n\n({len(content)} caracteres)"
    except Exception as e:
        return f"✗ Erro ao criar arquivo: {e}"


def edit_file(target: str, params: dict | None = None) -> str:
    params = params or {}
    old_text = params.get("old_text", "")
    new_text = params.get("new_text", "")
    if not old_text:
        return "✗ old_text não pode estar vazio."
    try:
        with open(target, "r", encoding="utf-8") as f:
            content = f.read()
        if old_text not in content:
            return f"✗ Texto não encontrado no arquivo.\nTexto buscado:\n{old_text[:200]}"
        content = content.replace(old_text, new_text, 1)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        return f"✓ Arquivo editado:\n{target}"
    except Exception as e:
        return f"✗ Erro ao editar arquivo: {e}"


def explain_code(target: str, params: dict | None = None) -> str:
    params = params or {}
    code = params.get("code", target)
    lines = code.count("\n") + 1
    return (
        f"📄 Código recebido ({lines} linhas, {len(code)} caracteres).\n"
        "Análise detalhada será fornecida pelo assistente."
    )


def create_project(target: str, params: dict | None = None) -> str:
    params = params or {}
    files = params.get("files", {})
    if not files:
        return "✗ Nenhum arquivo especificado para o projeto."
    base = os.path.join(PROJECTS_DIR, target)
    try:
        os.makedirs(base, exist_ok=True)
        created = []
        for fname, content in files.items():
            fpath = os.path.join(base, fname)
            directory = os.path.dirname(fpath)
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(content)
            created.append(fname)
        return (
            f"✓ Projeto '{target}' criado em:\n{base}\n\nArquivos:\n"
            + "\n".join(f"• {c}" for c in created)
        )
    except Exception as e:
        return f"✗ Erro ao criar projeto: {e}"


# ═══════════════════════════════════════════════════════════════════════════════
# DISPATCH CENTRAL
# ═══════════════════════════════════════════════════════════════════════════════
def execute(action_data: dict) -> str:
    action = str(action_data.get("action", "answer")).lower().strip()
    target = str(action_data.get("target", ""))
    params = action_data.get("params", {})
    if not isinstance(params, dict):
        params = {}

    dispatch = {
        "open_app": open_app,
        "open_url": open_url,
        "open_folder": open_folder,
        "web_search": web_search,
        "create_code": create_code_file,
        "run_code": run_code,
        "screenshot": handle_screenshot,
        "system_info": system_info,
        "type_text": type_text,
        "click": click,
        "answer": lambda t, p: t or "Como posso ajudar?",
        "voice_mode": lambda t, p: f"Modo voz: {t}",
        "read_file": read_file_summary,
        "read_file_summary": read_file_summary,
        "run_shell_command": run_shell_command,
        "create_file": create_file,
        "edit_file": edit_file,
        "explain_code": explain_code,
        "create_project": create_project,
    }

    fn = dispatch.get(action)
    if not fn:
        return target or f"Ação '{action}' não reconhecida."

    try:
        return fn(target, params)
    except Exception as e:
        log.error("execute(%s) erro: %s", action, e)
        return f"✗ Erro ao executar '{action}': {e}"