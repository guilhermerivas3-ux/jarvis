from pathlib import Path


def read_txt(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def read_pdf(path: str) -> str:
    from pypdf import PdfReader

    reader = PdfReader(path)
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts)


def read_docx(path: str) -> str:
    from docx import Document

    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs)


def read_file(path: str, max_chars: int = 12000) -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")

    ext = p.suffix.lower()

    if ext in [".txt", ".md", ".py", ".json", ".js", ".cpp", ".c", ".html", ".css"]:
        content = read_txt(path)
    elif ext == ".pdf":
        content = read_pdf(path)
    elif ext == ".docx":
        content = read_docx(path)
    else:
        raise ValueError(f"Formato não suportado: {ext}")

    return content[:max_chars]