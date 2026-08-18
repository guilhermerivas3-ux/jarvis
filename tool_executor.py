"""
tool_executor.py — Executor de Ferramentas do Jarvis v4.0
─────────────────────────────────────────────────────────
Mapeia nomes de tools para funções reais em automation.py.
"""

import json
import logging
from typing import Any

from automation import (
    open_app,
    open_url,
    open_folder,
    web_search,
    create_code_file,
    run_code,
    handle_screenshot,
    system_info,
    type_text,
    click,
    read_file_summary,
    run_shell_command,
    create_file,
    edit_file,
    explain_code,
    create_project,
)

log = logging.getLogger("jarvis.tool_executor")


def execute_tool(name: str, arguments: dict) -> str:
    """
    Executa uma ferramenta pelo nome com os argumentos fornecidos.
    Sempre retorna uma string (sucesso ou erro).
    """
    log.info("▶ Tool: %s | args: %s", name, arguments)

    try:
        if name == "answer":
            return arguments.get("response", "")

        if name == "open_app":
            return open_app(arguments.get("app_name", ""))

        if name == "open_url":
            return open_url(
                arguments.get("url", ""),
                {"browser": arguments.get("browser", "default")},
            )

        if name == "open_folder":
            return open_folder(arguments.get("folder", ""))

        if name == "web_search":
            return web_search(arguments.get("query", ""))

        if name == "create_code":
            return create_code_file(
                arguments.get("description", ""),
                {
                    "lang": arguments.get("lang", "python"),
                    "editor": arguments.get("editor", ""),
                    "run_after": arguments.get("run_after", False),
                },
            )

        if name == "run_code":
            return run_code(arguments.get("filepath", ""))

        if name == "screenshot":
            return handle_screenshot(
                arguments.get("mode", "capture"),
                {"question": arguments.get("question", "")},
            )

        if name == "system_info":
            return system_info(arguments.get("target", "all"))

        if name == "type_text":
            return type_text(arguments.get("text", ""))

        if name == "click":
            return click("", {"x": arguments.get("x", 0), "y": arguments.get("y", 0)})

        if name == "read_file":
            return read_file_summary(arguments.get("filepath", ""))

        if name == "run_shell_command":
            return run_shell_command(arguments.get("command", ""))

        if name == "create_file":
            return create_file(
                arguments.get("filepath", ""),
                {"content": arguments.get("content", "")},
            )

        if name == "edit_file":
            return edit_file(
                arguments.get("filepath", ""),
                {
                    "old_text": arguments.get("old_text", ""),
                    "new_text": arguments.get("new_text", ""),
                },
            )

        if name == "explain_code":
            return explain_code(arguments.get("code", ""))

        if name == "create_project":
            return create_project(
                arguments.get("name", ""),
                {"files": arguments.get("files", {})},
            )

        return f"✗ Ferramenta '{name}' não implementada."

    except Exception as e:
        log.exception("Erro ao executar tool %s", name)
        return f"✗ Erro na ferramenta '{name}': {e}"