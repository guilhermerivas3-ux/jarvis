"""
computer_control.py — Controle Avançado do Computador do Jarvis v4.5
────────────────────────────────────────────────────────────────────
Mouse, teclado, clipboard, screenshot, form filling, random data.
Baseado em PyAutoGUI com fallbacks seguros.
"""

import json
import sys
import time
import random
import string
import subprocess
import platform
import logging
from pathlib import Path

log = logging.getLogger("jarvis.computer_control")

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.05
    _PYAUTOGUI = True
except ImportError:
    _PYAUTOGUI = False
    log.warning("PyAutoGUI não instalado. computer_control desativado.")

try:
    import pyperclip
    _PYPERCLIP = True
except ImportError:
    _PYPERCLIP = False


def _ensure_pyautogui():
    if not _PYAUTOGUI:
        raise RuntimeError("PyAutoGUI não instalado. Execute: pip install pyautogui")


# ── Random Data Generator ───────────────────────────────────────────────────

_FIRST_NAMES = [
    "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Drew", "Quinn",
    "Avery", "Blake", "Cameron", "Dakota", "Emerson", "Finley", "Harper"
]
_LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Wilson", "Moore", "Taylor", "Anderson", "Thomas", "Jackson"
]
_DOMAINS = ["gmail.com", "yahoo.com", "outlook.com", "proton.me", "mail.com"]


def generate_random_data(data_type: str) -> str:
    dt = data_type.lower().strip()

    if dt == "first_name":
        return random.choice(_FIRST_NAMES)
    elif dt == "last_name":
        return random.choice(_LAST_NAMES)
    elif dt == "name":
        return f"{random.choice(_FIRST_NAMES)} {random.choice(_LAST_NAMES)}"
    elif dt == "email":
        first = random.choice(_FIRST_NAMES).lower()
        last = random.choice(_LAST_NAMES).lower()
        num = random.randint(10, 999)
        return f"{first}.{last}{num}@{random.choice(_DOMAINS)}"
    elif dt == "username":
        first = random.choice(_FIRST_NAMES).lower()
        num = random.randint(100, 9999)
        return f"{first}{num}"
    elif dt == "password":
        chars = string.ascii_letters + string.digits + "!@#$%"
        pwd = (
            random.choice(string.ascii_uppercase) +
            random.choice(string.digits) +
            random.choice("!@#$%") +
            "".join(random.choices(chars, k=9))
        )
        return "".join(random.sample(pwd, len(pwd)))
    elif dt == "phone":
        return f"+1{random.randint(200,999)}{random.randint(1000000,9999999)}"
    elif dt == "birthday":
        year = random.randint(1980, 2000)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        return f"{month:02d}/{day:02d}/{year}"
    elif dt == "address":
        num = random.randint(100, 9999)
        street = random.choice(["Main St", "Oak Ave", "Park Blvd", "Elm St", "Cedar Ln"])
        return f"{num} {street}"
    elif dt == "zip_code":
        return str(random.randint(10000, 99999))
    elif dt == "city":
        return random.choice(["New York", "Los Angeles", "Chicago", "Houston", "Phoenix"])

    return f"random_{data_type}_{random.randint(1000,9999)}"


# ── Core Functions ───────────────────────────────────────────────────────────

def _type_text(text: str, interval: float = 0.03) -> str:
    _ensure_pyautogui()
    time.sleep(0.3)
    pyautogui.typewrite(text, interval=interval)
    return f"✓ Digitado: {text[:50]}{'...' if len(text) > 50 else ''}"


def _click(x: int = None, y: int = None, button: str = "left", clicks: int = 1, image: str = None) -> str:
    _ensure_pyautogui()
    if image:
        try:
            loc = pyautogui.locateCenterOnScreen(image, confidence=0.8)
            if loc:
                pyautogui.click(loc.x, loc.y, button=button, clicks=clicks)
                return f"✓ Clicado na imagem: {image}"
            return f"✗ Imagem não encontrada na tela: {image}"
        except Exception as e:
            return f"✗ Falha ao clicar na imagem: {e}"

    if x is not None and y is not None:
        pyautogui.click(x, y, button=button, clicks=clicks)
        return f"✓ Clicado em ({x}, {y}) com botão {button}"

    pyautogui.click(button=button, clicks=clicks)
    return "✓ Clicado na posição atual"


def _hotkey(*keys) -> str:
    _ensure_pyautogui()
    pyautogui.hotkey(*keys)
    return f"✓ Hotkey: {'+'.join(keys)}"


def _press(key: str) -> str:
    _ensure_pyautogui()
    pyautogui.press(key)
    return f"✓ Pressionado: {key}"


def _scroll(direction: str = "down", amount: int = 3) -> str:
    _ensure_pyautogui()
    clicks = amount if direction in ("up", "right") else -amount
    if direction in ("up", "down"):
        pyautogui.scroll(clicks)
    else:
        pyautogui.hscroll(clicks)
    return f"✓ Rolado {direction} {amount} vezes"


def _move_mouse(x: int, y: int, duration: float = 0.3) -> str:
    _ensure_pyautogui()
    pyautogui.moveTo(x, y, duration=duration)
    return f"✓ Mouse movido para ({x}, {y})"


def _drag(x1: int, y1: int, x2: int, y2: int, duration: float = 0.5) -> str:
    _ensure_pyautogui()
    pyautogui.moveTo(x1, y1, duration=0.2)
    pyautogui.dragTo(x2, y2, duration=duration)
    return f"✓ Arrastado de ({x1},{y1}) para ({x2},{y2})"


def _clipboard_copy() -> str:
    if _PYPERCLIP:
        return pyperclip.paste()
    _hotkey("ctrl", "c")
    time.sleep(0.2)
    return "✓ Copiado para clipboard"


def _clipboard_set(text: str) -> str:
    if _PYPERCLIP:
        pyperclip.copy(text)
        time.sleep(0.1)
        _hotkey("ctrl", "v")
        return f"✓ Colado: {text[:50]}"
    return "✗ pyperclip não disponível"


def _screenshot(save_path: str = None) -> str:
    _ensure_pyautogui()
    if not save_path:
        save_path = str(Path.home() / "Desktop" / f"jarvis_screenshot_{int(time.time())}.png")
    img = pyautogui.screenshot()
    img.save(save_path)
    return f"✓ Screenshot salvo: {save_path}"


def _wait(seconds: float) -> str:
    time.sleep(seconds)
    return f"✓ Aguardado {seconds}s"


def _wait_for_image(image_path: str, timeout: int = 10) -> str:
    _ensure_pyautogui()
    start = time.time()
    while time.time() - start < timeout:
        try:
            loc = pyautogui.locateCenterOnScreen(image_path, confidence=0.8)
            if loc:
                return f"✓ Imagem encontrada em ({loc.x}, {loc.y})"
        except Exception:
            pass
        time.sleep(0.5)
    return f"✗ Imagem não encontrada em {timeout}s: {image_path}"


def _get_screen_size() -> str:
    _ensure_pyautogui()
    w, h = pyautogui.size()
    return f"{w}x{h}"


def _focus_window(title: str) -> str:
    if platform.system() == "Windows":
        try:
            script = f'(New-Object -ComObject WScript.Shell).AppActivate("{title}")'
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", script],
                capture_output=True, timeout=5
            )
            time.sleep(0.3)
            return f"✓ Janela focada: {title}"
        except Exception as e:
            return f"✗ Não foi possível focar janela: {e}"
    return "✗ Foco de janela suportado apenas no Windows"


def _clear_field() -> str:
    _hotkey("ctrl", "a")
    time.sleep(0.1)
    _press("delete")
    return "✓ Campo limpo"


def _smart_type(text: str, clear_first: bool = True) -> str:
    _ensure_pyautogui()
    if clear_first:
        _clear_field()
        time.sleep(0.1)
    if len(text) > 20 and _PYPERCLIP:
        pyperclip.copy(text)
        time.sleep(0.1)
        pyautogui.hotkey("ctrl", "v")
        return f"✓ Smart-typed (clipboard): {text[:50]}"
    else:
        pyautogui.typewrite(text, interval=0.04)
        return f"✓ Smart-typed: {text[:50]}"


# ── Public API ───────────────────────────────────────────────────────────────

def computer_control(parameters: dict) -> str:
    """
    API pública para controle do computador.
    """
    action = (parameters or {}).get("action", "").lower().strip()
    if not action:
        return "✗ Especifique uma ação para computer_control."

    log.info("▶ computer_control: %s", action)

    try:
        if action == "type":
            return _type_text(parameters.get("text", ""))
        elif action == "smart_type":
            return _smart_type(parameters.get("text", ""), parameters.get("clear_first", True))
        elif action in ("click", "left_click"):
            return _click(
                x=parameters.get("x"),
                y=parameters.get("y"),
                button="left",
                clicks=1,
                image=parameters.get("image")
            )
        elif action == "double_click":
            return _click(
                x=parameters.get("x"),
                y=parameters.get("y"),
                button="left",
                clicks=2,
                image=parameters.get("image")
            )
        elif action == "right_click":
            return _click(
                x=parameters.get("x"),
                y=parameters.get("y"),
                button="right",
                clicks=1
            )
        elif action == "move":
            return _move_mouse(
                x=int(parameters.get("x", 0)),
                y=int(parameters.get("y", 0)),
                duration=float(parameters.get("duration", 0.3))
            )
        elif action == "drag":
            return _drag(
                x1=int(parameters.get("x1", 0)),
                y1=int(parameters.get("y1", 0)),
                x2=int(parameters.get("x2", 0)),
                y2=int(parameters.get("y2", 0))
            )
        elif action == "hotkey":
            keys = parameters.get("keys", "")
            if isinstance(keys, str):
                keys = [k.strip() for k in keys.split("+")]
            return _hotkey(*keys)
        elif action == "press":
            return _press(parameters.get("key", "enter"))
        elif action == "scroll":
            return _scroll(
                direction=parameters.get("direction", "down"),
                amount=int(parameters.get("amount", 3))
            )
        elif action == "copy":
            return _clipboard_copy()
        elif action == "paste":
            return _clipboard_set(parameters.get("text", ""))
        elif action == "screenshot":
            return _screenshot(parameters.get("path"))
        elif action == "wait":
            return _wait(float(parameters.get("seconds", 1.0)))
        elif action == "wait_image":
            return _wait_for_image(
                parameters.get("image", ""),
                timeout=int(parameters.get("timeout", 10))
            )
        elif action == "clear_field":
            return _clear_field()
        elif action == "focus_window":
            return _focus_window(parameters.get("title", ""))
        elif action == "screen_size":
            return _get_screen_size()
        elif action == "random_data":
            return generate_random_data(parameters.get("type", "name"))
        else:
            return f"✗ Ação desconhecida: '{action}'"

    except Exception as e:
        log.exception("Erro em computer_control")
        return f"✗ computer_control falhou: {e}"