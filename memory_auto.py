from obsidian_tools import create_note

TRIGGERS = [
    "aprendi",
    "importante",
    "lembra disso",
    "guarda isso",
    "anota",
    "descobri",
    "isso é"
]

def auto_save(text: str):
    lower = text.lower()

    if not any(t in lower for t in TRIGGERS):
        return None

    title = " ".join(text.split()[:5])

    try:
        create_note(title, text)
        return f"🧠 Memória salva: {title}"
    except Exception as e:
        return f"Erro ao salvar memória: {e}"