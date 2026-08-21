"""
backup.py - Backup local automatico (zero tokens)

Copia o vault Obsidian + projeto Jarvis para ~/Backups/<timestamp>/
Mantem apenas os KEEP backups mais recentes.
Uso: python backup.py   (agendado via Task Scheduler)
"""
import os
import shutil
import datetime

BACKUP_ROOT = os.path.join(os.path.expanduser("~"), "Backups")
KEEP = 10

TARGETS = [
    (os.path.join(os.path.expanduser("~"), "Documents", "Obsidian"), "obsidian"),
    (os.path.join(os.path.expanduser("~"), "Desktop", "jarvis"), "jarvis-projeto"),
]

_IGNORE = shutil.ignore_patterns(
    "__pycache__", ".git", "memory_db", "*.log", "build", "dist",
    ".obsidian", ".trash", "node_modules", ".venv", "venv",
)


def _prune_old():
    try:
        dirs = sorted(
            d for d in os.listdir(BACKUP_ROOT)
            if os.path.isdir(os.path.join(BACKUP_ROOT, d))
        )
        for old in dirs[:-KEEP]:
            shutil.rmtree(os.path.join(BACKUP_ROOT, old), ignore_errors=True)
    except Exception:
        pass


def run() -> str:
    os.makedirs(BACKUP_ROOT, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = os.path.join(BACKUP_ROOT, stamp)
    done = []
    for src, name in TARGETS:
        if not os.path.exists(src):
            continue
        shutil.copytree(src, os.path.join(dest, name), ignore=_IGNORE)
        done.append(name)
    _prune_old()
    return f"Backup OK: {dest} ({', '.join(done)})"


if __name__ == "__main__":
    try:
        print(run())
    except Exception as e:
        print("Backup erro:", e)
