"""
code_helper.py — Agente de Código do Jarvis v4.5
────────────────────────────────────────────────
Geração, edição, execução e auto-correção de código.
Build loop: escreve → executa → corrige (máx 3 tentativas).
"""

import subprocess
import sys
import json
import re
import time
import os
import logging
from pathlib import Path

from ai import generate_code, use_gpt

log = logging.getLogger("jarvis.code_helper")

BASE_DIR = Path(__file__).resolve().parent
PROJECTS_DIR = Path.home() / "Desktop" / "jarvis_projects"
MAX_BUILD_ATTEMPTS = 3


def _clean_code(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
    text = re.sub(r"\n?```$", "", text)
    return text.strip()


def _resolve_save_path(output_path: str, language: str) -> Path:
    ext_map = {
        "python": ".py", "py": ".py",
        "javascript": ".js", "js": ".js",
        "typescript": ".ts", "ts": ".ts",
        "html": ".html", "css": ".css",
        "java": ".java", "cpp": ".cpp", "c": ".c",
        "bash": ".sh", "shell": ".sh", "powershell": ".ps1",
        "sql": ".sql", "json": ".json", "rust": ".rs", "go": ".go",
    }
    if output_path:
        p = Path(output_path)
        return p if p.is_absolute() else PROJECTS_DIR / p
    ext = ext_map.get((language or "python").lower(), ".py")
    os.makedirs(PROJECTS_DIR, exist_ok=True)
    return PROJECTS_DIR / f"jarvis_code{ext}"


def _read_file(file_path: str) -> tuple[str, str]:
    if not file_path:
        return "", "Nenhum caminho fornecido."
    p = Path(file_path)
    if not p.exists():
        return "", f"Arquivo não encontrado: {file_path}"
    try:
        return p.read_text(encoding="utf-8"), ""
    except Exception as e:
        return "", f"Não foi possível ler: {e}"


def _save_file(path: Path, content: str) -> str:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"Salvo em: {path}"
    except Exception as e:
        return f"Não foi possível salvar: {e}"


def _preview(code: str, lines: int = 10) -> str:
    all_lines = code.splitlines()
    preview = "\n".join(all_lines[:lines])
    suffix = f"\n... ({len(all_lines) - lines} linhas a mais)" if len(all_lines) > lines else ""
    return preview + suffix


def _has_error(output: str) -> bool:
    error_signals = ["error", "exception", "traceback", "syntaxerror",
                     "nameerror", "typeerror", "stderr", "failed", "crash",
                     "erro", "exceção", "falha"]
    return any(s in output.lower() for s in error_signals)


def _run_file(path: Path, args: list, timeout: int) -> str:
    interpreters = {
        ".py": [sys.executable],
        ".js": ["node"],
        ".ts": ["ts-node"],
        ".sh": ["bash"],
        ".ps1": ["powershell", "-File"],
        ".rb": ["ruby"],
        ".php": ["php"],
    }
    interp = interpreters.get(path.suffix.lower())
    if not interp:
        return f"✗ Nenhum interpretador para {path.suffix}."

    try:
        result = subprocess.run(
            interp + [str(path)] + (args or []),
            capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            timeout=timeout, cwd=str(path.parent)
        )
        output = result.stdout.strip()
        error = result.stderr.strip()
        parts = []
        if output:
            parts.append(f"Saída:\n{output}")
        if error:
            parts.append(f"Stderr:\n{error}")
        return "\n\n".join(parts) if parts else "✓ Executado sem saída."

    except subprocess.TimeoutExpired:
        return f"✗ Timeout após {timeout}s."
    except FileNotFoundError:
        return f"✗ Interpretador não encontrado: {interp[0]}."
    except Exception as e:
        return f"✗ Erro de execução: {e}"


def _fix_code(code: str, error_output: str, description: str) -> str:
    if not use_gpt():
        # Fallback: instruções genéricas
        return code + "\n# TODO: Corrigir erro baseado em:\n# " + error_output.replace("\n", "\n# ")

    from ai import ask_ai
    prompt = (
        "Você é um expert debugger. O código abaixo falhou com o erro mostrado. "
        "Corrija-o. Retorne APENAS o código corrigido — sem explicação, sem markdown, sem backticks.\n\n"
        f"Objetivo original: {description}\n\n"
        f"Erro:\n{error_output[:2000]}\n\n"
        f"Código quebrado:\n{code}\n\n"
        f"Código corrigido:"
    )
    try:
        result = ask_ai(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=3000
        )
        return _clean_code(result.get("content", code))
    except Exception as e:
        log.warning("Falha ao corrigir com GPT: %s", e)
        return code


# ── Actions ──────────────────────────────────────────────────────────────────

def _write(description: str, language: str, output_path: str) -> tuple[str, Path]:
    lang = language or "python"
    code = generate_code(description, lang)
    path = _resolve_save_path(output_path, lang)
    _save_file(path, code)
    return code, path


def _build(description: str, language: str, output_path: str, args: list, timeout: int) -> str:
    if not description:
        return "✗ Descreva o que você quer que eu construa."

    lang = language or "python"

    try:
        code, path = _write(description, lang, output_path)
        log.info("Código escrito: %s", path)
    except Exception as e:
        return f"✗ Não foi possível escrever o código inicial: {e}"

    last_output = ""
    for attempt in range(1, MAX_BUILD_ATTEMPTS + 1):
        log.info("Tentativa %d/%d", attempt, MAX_BUILD_ATTEMPTS)
        last_output = _run_file(path, args, timeout)

        if not _has_error(last_output):
            return (
                f"✓ Build completo após {attempt} tentativa{'s' if attempt > 1 else ''}.\n"
                f"Arquivo: {path}\n\n{last_output}"
            )

        log.info("Erro na tentativa %d, corrigindo...", attempt)
        try:
            code = _fix_code(code, last_output, description)
            _save_file(path, code)
        except Exception as e:
            return f"✗ Não foi possível corrigir na tentativa {attempt}: {e}"

    return (
        f"✗ Não consegui construir uma versão funcional após {MAX_BUILD_ATTEMPTS} tentativas.\n"
        f"Último erro: {last_output[:300]}\n\n"
        f"Último código salvo em: {path}"
    )


def _write_action(description: str, language: str, output_path: str) -> str:
    if not description:
        return "✗ Descreva o que você quer que eu escreva."
    try:
        code, path = _write(description, language, output_path)
        return f"✓ Código escrito. {path}\n\nPrévia:\n{_preview(code)}"
    except Exception as e:
        return f"✗ Não foi possível gerar código: {e}"


def _edit_action(file_path: str, instruction: str) -> str:
    if not file_path:
        return "✗ Forneça o caminho do arquivo para editar."
    if not instruction:
        return "✗ Descreva a mudança a fazer."

    content, err = _read_file(file_path)
    if err:
        return err

    if not use_gpt():
        return "✗ Edição inteligente requer GPT online."

    from ai import ask_ai
    prompt = (
        "Você é um expert editor de código. Aplique a seguinte mudança no código abaixo. "
        "Retorne APENAS o código completo atualizado — sem explicação, sem markdown, sem backticks.\n\n"
        f"Mudança: {instruction}\n\n"
        f"Código original:\n{content}\n\n"
        f"Código atualizado:"
    )
    try:
        result = ask_ai(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=3000
        )
        edited = _clean_code(result.get("content", content))
    except Exception as e:
        return f"✗ Não foi possível editar: {e}"

    status = _save_file(Path(file_path), edited)
    return f"✓ Arquivo editado. {status}\n\nPrévia:\n{_preview(edited)}"


def _explain_action(file_path: str, code: str) -> str:
    if file_path and not code:
        code, err = _read_file(file_path)
        if err:
            return err
    if not code:
        return "✗ Forneça código ou caminho de arquivo para explicar."

    if not use_gpt():
        return "✗ Explicação inteligente requer GPT online."

    from ai import ask_ai
    prompt = (
        "Explique o que este código faz de forma clara e simples. "
        "Foque em: o que faz, como funciona, e detalhes importantes. "
        "Seja conciso — máximo 6 frases.\n\n"
        f"Código:\n{code[:4000]}\n\n"
        f"Explicação:"
    )
    try:
        result = ask_ai(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800
        )
        return result.get("content", "Não foi possível explicar.").strip()
    except Exception as e:
        return f"✗ Não foi possível explicar: {e}"


def _run_action(file_path: str, args: list, timeout: int) -> str:
    if not file_path:
        return "✗ Forneça o caminho do arquivo para executar."
    p = Path(file_path)
    if not p.exists():
        return f"✗ Arquivo não encontrado: {file_path}"
    return _run_file(p, args, timeout)


def _optimize_action(file_path: str, code: str, language: str, output_path: str) -> str:
    if file_path and not code:
        code, err = _read_file(file_path)
        if err:
            return err
    if not code:
        return "✗ Forneça código ou caminho para otimizar."

    if not use_gpt():
        return "✗ Otimização inteligente requer GPT online."

    lang = language or "python"
    from ai import ask_ai
    prompt = (
        f"Você é um expert desenvolvedor {lang}. Otimize o código abaixo para:\n"
        "1. Performance — elimine operações desnecessárias\n"
        "2. Legibilidade — nomes claros, formatação adequada\n"
        "3. Boas práticas — padrões modernos, tratamento de erros\n"
        "4. Remova código morto e comentários redundantes\n\n"
        "Retorne APENAS o código otimizado — sem explicação, sem markdown, sem backticks.\n\n"
        f"Código original:\n{code[:6000]}\n\n"
        f"Código otimizado:"
    )
    try:
        result = ask_ai(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=3000
        )
        optimized = _clean_code(result.get("content", code))
    except Exception as e:
        return f"✗ Não foi possível otimizar: {e}"

    save_path = Path(file_path) if file_path else _resolve_save_path(output_path, lang)
    status = _save_file(save_path, optimized)

    original_lines = len(code.splitlines())
    optimized_lines = len(optimized.splitlines())
    diff = original_lines - optimized_lines

    return (
        f"✓ Código otimizado. {status}\n"
        f"Linhas: {original_lines} → {optimized_lines} "
        f"({'−' if diff > 0 else '+'}{abs(diff)} linhas)\n\n"
        f"Prévia:\n{_preview(optimized)}"
    )


# ── Public API ───────────────────────────────────────────────────────────────

def code_helper(parameters: dict) -> str:
    """
    API pública do agente de código.
    """
    p = parameters or {}
    action = p.get("action", "auto").lower().strip()
    description = p.get("description", "").strip()
    language = p.get("language", "python").strip()
    output_path = p.get("output_path", "").strip()
    file_path = p.get("file_path", "").strip()
    code = p.get("code", "").strip()
    args = p.get("args", [])
    timeout = int(p.get("timeout", 30))
    instruction = p.get("instruction", "").strip()

    if action == "auto":
        # Detecção simples de intent
        desc_lower = description.lower()
        if any(k in desc_lower for k in ["escreva", "crie", "gere", "write", "create", "generate"]):
            action = "write"
        elif any(k in desc_lower for k in ["edite", "modifique", "mude", "edit", "modify", "change"]):
            action = "edit"
        elif any(k in desc_lower for k in ["explique", "o que faz", "explain", "what does"]):
            action = "explain"
        elif any(k in desc_lower for k in ["execute", "rode", "run", "teste"]):
            action = "run"
        elif any(k in desc_lower for k in ["construa", "build", "make it work", "tente"]):
            action = "build"
        elif any(k in desc_lower for k in ["otimize", "optimize", "melhore", "improve"]):
            action = "optimize"
        else:
            action = "write"
        log.info("Auto-detectado: %s", action)

    if action == "write":
        return _write_action(description, language, output_path)
    elif action == "edit":
        return _edit_action(file_path, description or instruction)
    elif action == "explain":
        return _explain_action(file_path, code)
    elif action == "run":
        return _run_action(file_path, args, timeout)
    elif action == "build":
        return _build(description, language, output_path, args, timeout)
    elif action == "optimize":
        return _optimize_action(file_path, code, language, output_path)
    else:
        return f"✗ Ação desconhecida: '{action}'. Use: write, edit, explain, run, build, optimize."