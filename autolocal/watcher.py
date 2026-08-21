"""
watcher.py - Watch de pastas: organiza arquivos novos por tipo (zero tokens)

Observa a pasta Downloads (e outras) e move arquivos novos para subpastas
organizadas. Ignora arquivos com menos de 60s (evita mover durante download).
Uso: python watcher.py   (agendado a cada 5 min)
"""
import os
import time
import shutil

WATCH = {
    os.path.join(os.path.expanduser("~"), "Downloads"): {
        ".jpg": "Imagens", ".jpeg": "Imagens", ".png": "Imagens",
        ".gif": "Imagens", ".webp": "Imagens", ".bmp": "Imagens",
        ".pdf": "Documentos", ".doc": "Documentos", ".docx": "Documentos",
        ".txt": "Documentos", ".md": "Documentos",
        ".xls": "Planilhas", ".xlsx": "Planilhas", ".csv": "Planilhas",
        ".mp4": "Videos", ".mkv": "Videos", ".avi": "Videos", ".mov": "Videos",
        ".mp3": "Audio", ".wav": "Audio",
        ".zip": "Compactados", ".rar": "Compactados", ".7z": "Compactados",
        ".exe": "Instaladores", ".msi": "Instaladores",
        ".py": "Codigo", ".js": "Codigo", ".html": "Codigo", ".css": "Codigo",
    },
}

MIN_AGE_SECONDS = 60
MOVED_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "watcher.log")


def _log(msg: str):
    with open(MOVED_LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%d/%m %H:%M:%S')}] {msg}\n")
    print(msg)


def run() -> int:
    moved = 0
    now = time.time()
    for folder, rules in WATCH.items():
        if not os.path.isdir(folder):
            continue
        try:
            entries = os.listdir(folder)
        except Exception:
            continue
        for name in entries:
            src = os.path.join(folder, name)
            try:
                if not os.path.isfile(src):
                    continue
                if now - os.path.getmtime(src) < MIN_AGE_SECONDS:
                    continue
                ext = os.path.splitext(name)[1].lower()
                if ext not in rules:
                    continue
                sub = os.path.join(folder, rules[ext])
                os.makedirs(sub, exist_ok=True)
                dest = os.path.join(sub, name)
                if os.path.exists(dest):
                    base, e = os.path.splitext(name)
                    dest = os.path.join(sub, f"{base}_{int(now)}{e}")
                shutil.move(src, dest)
                _log(f"Movido: {name} -> {rules[ext]}/")
                moved += 1
            except Exception:
                continue
    return moved


if __name__ == "__main__":
    print(f"Arquivos organizados: {run()}")
