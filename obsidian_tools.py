import os
from datetime import datetime

VAULT_PATH = os.path.join(os.path.expanduser("~"), "Documents", "JarvisBrain")


def _sanitize_filename(name: str) -> str:
    return "".join(c for c in name if c.isalnum() or c in " _-").strip()


def create_note(title: str, content: str, folder: str = "Notas"):
    try:
        safe_title = _sanitize_filename(title)
        folder_path = os.path.join(VAULT_PATH, folder)
        os.makedirs(folder_path, exist_ok=True)

        file_path = os.path.join(folder_path, f"{safe_title}.md")

        now = datetime.now().strftime("%d/%m/%Y %H:%M")

        text = f"# {safe_title}\n\n"
        text += f"> Criado em: {now}\n\n"
        text += content.strip() + "\n"

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(text)

        return f"✔ Nota '{safe_title}' criada"

    except Exception as e:
        return f"✗ Erro: {e}"


def read_note(title: str, folder: str = "Notas"):
    try:
        safe_title = _sanitize_filename(title)
        file_path = os.path.join(VAULT_PATH, folder, f"{safe_title}.md")

        if not os.path.exists(file_path):
            return "Nota não encontrada"

        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    except Exception as e:
        return f"✗ Erro: {e}"