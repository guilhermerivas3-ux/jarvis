"""
ui.py — Interface JARVIS HUD v5.0
─────────────────────────────────
• Interface estilo Jarvis circular animado
• Compatível com main.py/process_fn/speak_fn/listen_fn
• Compatível com action_router.register_status_callback(app.set_action_status)
• Estados: IDLE | LISTENING | THINKING | EXECUTING | SPEAKING | MUTED
• Chat funcional + histórico + voz + upload de arquivo
"""

import os
import math
import time
import random
import threading
from datetime import datetime
from tkinter import filedialog
import tkinter as tk
from typing import Callable, Optional

try:
    import customtkinter as ctk
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
except ImportError:
    raise SystemExit("Execute: pip install customtkinter")

from memory import get_sessions, get_session_messages


# ═══════════════════════════════════════════════════════════════════════════════
# CORES / FONTES
# ═══════════════════════════════════════════════════════════════════════════════

C = {
    "bg": "#080C16",
    "panel": "#111726",
    "panel2": "#0D1420",
    "card": "#111726",
    "input": "#0D1420",
    "border": "#232D42",
    "border2": "#2E3A52",
    "cyan": "#00E5FF",
    "cyan2": "#00B8D4",
    "cyan_dim": "#67E8F9",
    "blue": "#8B5CF6",
    "green": "#10B981",
    "amber": "#F59E0B",
    "red": "#EF4444",
    "text": "#E2E8F0",
    "text2": "#94A3B8",
    "muted": "#64748B",
    "user": "#8B5CF6",
}

FT = {
    "small": ("Segoe UI", 9),
    "normal": ("Segoe UI", 11),
    "medium": ("Segoe UI", 12),
    "title": ("Consolas", 18, "bold"),
    "big": ("Consolas", 30, "bold"),
    "btn": ("Segoe UI", 10, "bold"),
}


try:
    from audio import VoiceState

    VOICE_STATE_UI = {
        VoiceState.IDLE: ("🔴", "AGUARDANDO ATIVAÇÃO", C["muted"]),
        VoiceState.LISTENING: ("🟡", "OUVINDO…", C["amber"]),
        VoiceState.PROCESSING: ("🔵", "PROCESSANDO…", C["cyan"]),
        VoiceState.SPEAKING: ("🟢", "RESPONDENDO…", C["green"]),
    }
except Exception:
    VOICE_STATE_UI = {}


# ═══════════════════════════════════════════════════════════════════════════════
# COMPONENTES
# ═══════════════════════════════════════════════════════════════════════════════

class HUDButton(ctk.CTkButton):
    def __init__(self, parent, **kw):
        kw.setdefault("fg_color", "transparent")
        kw.setdefault("hover_color", "#1A2233")
        kw.setdefault("border_color", C["border"])
        kw.setdefault("border_width", 1)
        kw.setdefault("corner_radius", 6)
        kw.setdefault("font", FT["btn"])
        kw.setdefault("text_color", C["cyan"])
        super().__init__(parent, **kw)


class HUDFrame(ctk.CTkFrame):
    def __init__(self, parent, **kw):
        kw.setdefault("fg_color", C["panel"])
        kw.setdefault("corner_radius", 8)
        kw.setdefault("border_width", 1)
        kw.setdefault("border_color", C["border"])
        super().__init__(parent, **kw)


class SectionHeader(ctk.CTkFrame):
    def __init__(self, parent, label: str):
        super().__init__(parent, fg_color="transparent")
        spaced = " ".join(label.upper())
        ctk.CTkLabel(
            self,
            text="\u25c8 " + spaced,
            font=("Consolas", 10, "bold"),
            text_color=C["text2"],
        ).pack(side="left", padx=(0, 8))
        ctk.CTkFrame(self, height=1, fg_color=C["border"]).pack(
            side="left", fill="x", expand=True
        )


class GaugeBar(ctk.CTkFrame):
    def __init__(self, parent, label: str):
        super().__init__(parent, fg_color="transparent")
        self.columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self,
            text=label,
            font=FT["small"],
            text_color=C["text2"],
            width=40,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self.bar = ctk.CTkProgressBar(
            self,
            height=3,
            corner_radius=2,
            fg_color="#1C2536",
            progress_color=C["green"],
        )
        self.bar.grid(row=0, column=1, sticky="ew", padx=6)
        self.bar.set(0)

        self.val = ctk.CTkLabel(
            self,
            text="0%",
            font=FT["small"],
            text_color=C["cyan"],
            width=38,
            anchor="e",
        )
        self.val.grid(row=0, column=2)

    def update(self, pct: float):
        v = max(0.0, min(1.0, pct / 100))
        self.bar.set(v)

        if v < 0.65:
            color = C["green"]
        elif v < 0.85:
            color = C["amber"]
        else:
            color = C["red"]

        self.bar.configure(progress_color=color)
        self.val.configure(text=f"{pct:.0f}%", text_color=color)


# ═══════════════════════════════════════════════════════════════════════════════
# ORB JARVIS
# ═══════════════════════════════════════════════════════════════════════════════

class JarvisOrb(tk.Canvas):
    def __init__(self, parent, width=520, height=360):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=C["bg"],
            highlightthickness=0,
        )
        self.w = width
        self.h = height
        self.cx = width // 2
        self.cy = height // 2
        self.tick = 0
        self.state = "IDLE"
        self.status_text = "ONLINE"
        self.detail_text = "SISTEMA PRONTO"
        self._pulse = 0
        self._running = True
        self.after(16, self._animate)

    def set_state(self, state: str, detail: str = ""):
        self.state = (state or "IDLE").upper()
        if detail:
            self.detail_text = detail[:52]

        labels = {
            "IDLE": "ONLINE",
            "LISTENING": "LISTENING",
            "THINKING": "THINKING",
            "EXECUTING": "EXECUTING",
            "SPEAKING": "SPEAKING",
            "MUTED": "MUTED",
        }
        self.status_text = labels.get(self.state, self.state)

    def _state_color(self):
        if self.state == "SPEAKING":
            return C["green"]
        if self.state == "LISTENING":
            return C["amber"]
        if self.state == "THINKING":
            return C["cyan"]
        if self.state == "EXECUTING":
            return "#55e6ff"
        if self.state == "MUTED":
            return C["red"]
        return C["cyan"]

    def _animate(self):
        if not self._running:
            return

        self.tick += 1
        self.delete("all")

        color = self._state_color()
        t = self.tick

        # background grid
        for x in range(0, self.w, 42):
            self.create_line(x, 0, x, self.h, fill="#03111b")
        for y in range(0, self.h, 42):
            self.create_line(0, y, self.w, y, fill="#03111b")

        # central glow
        base_r = 74
        if self.state == "SPEAKING":
            base_r += random.randint(-6, 10)
        elif self.state == "LISTENING":
            base_r += int(6 * math.sin(t * 0.18))
        elif self.state == "THINKING":
            base_r += int(4 * math.sin(t * 0.12))
        elif self.state == "EXECUTING":
            base_r += int(8 * math.sin(t * 0.25))

        for i in range(9, 0, -1):
            r = base_r + i * 8
            intensity = max(20, 140 - i * 12)
            fill = self._fade_color(color, intensity)
            self.create_oval(
                self.cx - r,
                self.cy - r,
                self.cx + r,
                self.cy + r,
                outline="",
                fill=fill,
            )

        # rings
        for i in range(7):
            r = 88 + i * 18
            width = 1 if i % 2 else 2
            start = (t * (1.2 + i * 0.18) + i * 45) % 360
            extent = 250 - i * 14
            self.create_arc(
                self.cx - r,
                self.cy - r,
                self.cx + r,
                self.cy + r,
                start=start,
                extent=extent,
                outline=color,
                width=width,
                style="arc",
            )

        # rotating scanner arcs
        for i in range(3):
            r = 156 + i * 22
            start = (t * (2.5 + i) + i * 120) % 360
            self.create_arc(
                self.cx - r,
                self.cy - r,
                self.cx + r,
                self.cy + r,
                start=start,
                extent=45,
                outline=C["cyan2"],
                width=2,
                style="arc",
            )

        # crosshair
        ch = 155
        gap = 52
        self.create_line(self.cx - ch, self.cy, self.cx - gap, self.cy, fill=C["cyan_dim"])
        self.create_line(self.cx + gap, self.cy, self.cx + ch, self.cy, fill=C["cyan_dim"])
        self.create_line(self.cx, self.cy - ch, self.cx, self.cy - gap, fill=C["cyan_dim"])
        self.create_line(self.cx, self.cy + gap, self.cx, self.cy + ch, fill=C["cyan_dim"])

        # corner brackets
        br = 170
        bl = 22
        for sx, sy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            x = self.cx + sx * br
            y = self.cy + sy * br
            self.create_line(x, y, x - sx * bl, y, fill=C["cyan_dim"], width=2)
            self.create_line(x, y, x, y - sy * bl, fill=C["cyan_dim"], width=2)

        # title
        self.create_text(
            self.cx,
            self.cy - 8,
            text="J.A.R.V.I.S",
            fill=C["text"],
            font=("Consolas", 18, "bold"),
        )

        self.create_text(
            self.cx,
            self.cy + 25,
            text="Just A Rather Very Intelligent System",
            fill=C["cyan_dim"],
            font=("Consolas", 8),
        )

        # status
        self.create_text(
            self.cx,
            self.h - 54,
            text=f"● {self.status_text}",
            fill=color,
            font=("Consolas", 12, "bold"),
        )
        self.create_text(
            self.cx,
            self.h - 32,
            text=self.detail_text,
            fill=C["text2"],
            font=("Consolas", 9),
        )

        # waveform
        bx0 = self.cx - 120
        by = self.h - 18
        for i in range(32):
            if self.state == "SPEAKING":
                h = random.randint(5, 24)
            elif self.state in ("THINKING", "EXECUTING"):
                h = int(8 + 7 * math.sin(t * 0.2 + i * 0.5))
            elif self.state == "LISTENING":
                h = int(5 + 5 * math.sin(t * 0.12 + i))
            else:
                h = 4
            x = bx0 + i * 8
            self.create_rectangle(x, by - h, x + 4, by, fill=color, outline="")

        self.after(16, self._animate)

    @staticmethod
    def _fade_color(hex_color: str, alpha: int):
        hex_color = hex_color.replace("#", "")
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        factor = alpha / 255
        return f"#{int(r * factor):02x}{int(g * factor):02x}{int(b * factor):02x}"


# ═══════════════════════════════════════════════════════════════════════════════
# MESSAGE BUBBLE
# ═══════════════════════════════════════════════════════════════════════════════

class MessageBubble(ctk.CTkFrame):
    def __init__(self, parent, text: str, role: str, ts: str = "", row: int = 0):
        is_user = role == "user"
        super().__init__(parent, fg_color="transparent")
        self.grid(row=row, column=0, padx=12, pady=4, sticky="ew")
        self.columnconfigure(0, weight=1)

        align = "e" if is_user else "w"
        wrap = ctk.CTkFrame(self, fg_color="transparent")
        wrap.grid(row=0, column=0, sticky=align)

        title = "VOCE" if is_user else "JARVIS"
        color = C["user"] if is_user else C["cyan"]

        ctk.CTkLabel(
            wrap,
            text="{0}  {1}".format(title, ts),
            font=("Consolas", 9, "bold"),
            text_color=color,
        ).pack(anchor=align, padx=3)

        bubble = ctk.CTkFrame(
            wrap,
            fg_color=C["panel2"] if is_user else C["card"],
            border_color=C["blue"] if is_user else C["border"],
            border_width=1,
            corner_radius=8,
        )
        bubble.pack(anchor=align)

        lines = max(text.count("\n") + 1, 1)
        height = max(38, min(lines * 20 + 26, 360))
        width = 620 if not is_user else 520

        tb = ctk.CTkTextbox(
            bubble,
            width=width,
            height=height,
            fg_color="transparent",
            text_color=C["text"],
            font=FT["normal"],
            wrap="word",
            activate_scrollbars=False,
        )
        tb.pack(padx=10, pady=8)
        tb.insert("1.0", text)
        tb.configure(state="disabled")

        # fade-in: bubble "acende" apos 120ms
        def _fade_in():
            try:
                bubble.configure(fg_color=("" if is_user else ""))
            except Exception:
                pass
        wrap.after(120, _fade_in)

        self._text = text
        menu = tk.Menu(
            tb,
            tearoff=0,
            bg=C["card"],
            fg=C["text"],
            activebackground=C["cyan_dim"],
            activeforeground=C["bg"],
            borderwidth=0,
        )
        menu.add_command(label="Copiar", command=self._copy)

        def _popup(event):
            try:
                menu.tk_popup(event.x_root, event.y_root)
            finally:
                menu.grab_release()

        tb.bind("<Button-3>", _popup)

    def _copy(self):
        self.clipboard_clear()
        self.clipboard_append(self._text)


class JarvisUI(ctk.CTk):
    def __init__(
        self,
        process_fn: Callable,
        speak_fn: Callable,
        listen_fn: Callable,
        new_session_fn: Optional[Callable] = None,
    ):
        super().__init__()

        self.process_fn = process_fn
        self.speak_fn = speak_fn
        self.listen_fn = listen_fn
        self.new_session_fn = new_session_fn

        self._processing = False
        self._listening = False
        self._voice_active = False
        self._voice_engine = None
        self._think_job = None
        self._think_tick = 0
        self._exec_label = ""
        self._tasks = []
        self._voice_log = []
        self._state = "IDLE"

        self._setup_window()
        self._build_layout()
        self._start_system_monitor()
        self._init_voice_engine()
        self._show_welcome()
        self._async_status()

    # ────────────────────────────────────────────────────────────────────────
    # WINDOW
    # ────────────────────────────────────────────────────────────────────────

    def _setup_window(self):
        self.title("J.A.R.V.I.S v4.5 - Personal AI System")
        self.geometry("1260x820")
        self.minsize(1080, 680)
        self.configure(fg_color=C["bg"])

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        icon = os.path.join(os.path.dirname(__file__), "jarvis.ico")
        if os.path.exists(icon):
            try:
                self.iconbitmap(icon)
            except Exception:
                pass

    def _build_layout(self):
        self._build_sidebar()
        self._build_center()
        self._build_right_panel()
        self._build_footer()

    def _build_footer(self):
        ft = ctk.CTkFrame(self, height=28, fg_color=C["panel"], corner_radius=0)
        ft.grid(row=1, column=0, columnspan=3, sticky="ew")
        ft.grid_propagate(False)
        ctk.CTkLabel(
            ft,
            text="J.A.R.V.I.S v4.5  |  IA local (Ollama qwen2.5)  |  Cerebro: OpenClaw",
            font=("Consolas", 9),
            text_color=C["muted"],
        ).pack(side="left", padx=12)
        self.lbl_footer_status = ctk.CTkLabel(
            ft,
            text="\u25cf ONLINE",
            font=("Consolas", 9, "bold"),
            text_color=C["green"],
        )
        self.lbl_footer_status.pack(side="right", padx=12)
        self._start_pulse()

    def _start_pulse(self):
        self._pulse_on = True
        self._pulse_state = False

        def _tick():
            if not getattr(self, "_pulse_on", False):
                return
            try:
                self._pulse_state = not self._pulse_state
                if hasattr(self, "lbl_footer_status"):
                    self.lbl_footer_status.configure(
                        text_color=C["green"] if self._pulse_state else "#065F46"
                    )
            except Exception:
                pass
            self.after(700, _tick)

        _tick()

    # ────────────────────────────────────────────────────────────────────────
    # SIDEBAR
    # ────────────────────────────────────────────────────────────────────────

    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=220, fg_color=C["panel"], corner_radius=0)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(
            sb,
            text="◈ JARVIS",
            font=("Consolas", 22, "bold"),
            text_color=C["cyan"],
        ).grid(row=0, column=0, padx=16, pady=(20, 2), sticky="w")

        ctk.CTkLabel(
            sb,
            text="PERSONAL AI SYSTEM",
            font=FT["small"],
            text_color=C["muted"],
        ).grid(row=1, column=0, padx=16, pady=(0, 12), sticky="w")

        HUDButton(
            sb,
            text="＋ NOVA CONVERSA",
            height=34,
            fg_color=C["blue"],
            text_color=C["text"],
            command=self._new_session,
        ).grid(row=2, column=0, padx=12, pady=(2, 12), sticky="ew")

        SectionHeader(sb, "HISTÓRICO").grid(row=3, column=0, padx=12, sticky="ew")

        self.sessions_scroll = ctk.CTkScrollableFrame(
            sb,
            fg_color="transparent",
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["cyan_dim"],
        )
        self.sessions_scroll.grid(row=4, column=0, padx=6, pady=8, sticky="nsew")
        self.sessions_scroll.grid_columnconfigure(0, weight=1)

        footer = ctk.CTkFrame(sb, fg_color="transparent")
        footer.grid(row=5, column=0, padx=12, pady=14, sticky="ew")

        self.lbl_model = ctk.CTkLabel(
            footer,
            text="○ Inicializando…",
            font=FT["small"],
            text_color=C["text2"],
        )
        self.lbl_model.pack(anchor="w")

        self.lbl_mem = ctk.CTkLabel(
            footer,
            text="◎ Memórias: —",
            font=FT["small"],
            text_color=C["muted"],
        )
        self.lbl_mem.pack(anchor="w")

        self._load_sessions()

    # ────────────────────────────────────────────────────────────────────────
    # CENTER
    # ────────────────────────────────────────────────────────────────────────

    def _build_center(self):
        center = ctk.CTkFrame(self, fg_color=C["bg"], corner_radius=0)
        center.grid(row=0, column=1, sticky="nsew")
        center.grid_columnconfigure(0, weight=1)
        center.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(center, fg_color=C["panel"], height=46, corner_radius=0)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_propagate(False)
        top.grid_columnconfigure(0, weight=1)

        self.lbl_session = ctk.CTkLabel(
            top,
            text="Nova Conversa",
            font=FT["medium"],
            text_color=C["text"],
        )
        self.lbl_session.grid(row=0, column=0, padx=18, pady=12, sticky="w")

        self.lbl_thinking = ctk.CTkLabel(
            top,
            text="",
            font=FT["small"],
            text_color=C["amber"],
        )
        self.lbl_thinking.grid(row=0, column=1, padx=18, pady=12, sticky="e")

        body = ctk.CTkFrame(center, fg_color=C["bg"])
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        orb_frame = ctk.CTkFrame(body, fg_color=C["bg"], height=370, corner_radius=0)
        orb_frame.grid(row=0, column=0, sticky="ew")
        orb_frame.grid_propagate(False)

        self.orb = JarvisOrb(orb_frame, width=620, height=360)
        self.orb.place(relx=0.5, rely=0.5, anchor="center")

        self.chat_area = ctk.CTkScrollableFrame(
            body,
            fg_color=C["bg"],
            corner_radius=0,
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["cyan_dim"],
        )
        self.chat_area.grid(row=1, column=0, sticky="nsew")
        self.chat_area.grid_columnconfigure(0, weight=1)

        self._build_input(center)

    def _build_input(self, parent):
        bar = ctk.CTkFrame(parent, fg_color=C["panel"], height=74, corner_radius=0)
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.grid(row=0, column=0, padx=14, pady=13, sticky="ew")
        inner.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            inner,
            placeholder_text="Digite um comando ou fale com o Jarvis…",
            fg_color=C["input"],
            border_color=C["border"],
            text_color=C["text"],
            placeholder_text_color=C["muted"],
            font=FT["medium"],
            height=44,
            corner_radius=4,
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.entry.bind("<Return>", lambda e: self._send())

        self.btn_send = HUDButton(
            inner,
            text="SEND ▸",
            width=88,
            height=44,
            fg_color=C["blue"],
            text_color=C["text"],
            command=self._send,
        )
        self.btn_send.grid(row=0, column=1, padx=(0, 6))

        self.btn_file = HUDButton(
            inner,
            text="📎",
            width=44,
            height=44,
            command=self._pick_file,
        )
        self.btn_file.grid(row=0, column=2, padx=(0, 6))

        self.btn_mic = HUDButton(
            inner,
            text="🎙",
            width=44,
            height=44,
            command=self._toggle_voice,
        )
        self.btn_mic.grid(row=0, column=3)

    # ────────────────────────────────────────────────────────────────────────
    # RIGHT PANEL
    # ────────────────────────────────────────────────────────────────────────

    def _build_right_panel(self):
        rp = ctk.CTkFrame(self, width=240, fg_color=C["panel"], corner_radius=0)
        rp.grid(row=0, column=2, sticky="nsew")
        rp.grid_propagate(False)
        rp.grid_rowconfigure(5, weight=1)

        mon = HUDFrame(rp)
        mon.grid(row=0, column=0, padx=10, pady=(16, 6), sticky="ew")
        SectionHeader(mon, "SISTEMA").pack(fill="x", padx=10, pady=(10, 6))

        self.cpu_bar = GaugeBar(mon, "CPU")
        self.cpu_bar.pack(fill="x", padx=10, pady=3)
        self.ram_bar = GaugeBar(mon, "RAM")
        self.ram_bar.pack(fill="x", padx=10, pady=3)
        self.disk_bar = GaugeBar(mon, "DISK")
        self.disk_bar.pack(fill="x", padx=10, pady=(3, 12))

        ai = HUDFrame(rp)
        ai.grid(row=1, column=0, padx=10, pady=6, sticky="ew")
        SectionHeader(ai, "NÚCLEO IA").pack(fill="x", padx=10, pady=(10, 6))

        self.lbl_ai_status = ctk.CTkLabel(
            ai,
            text="● OFFLINE",
            font=FT["medium"],
            text_color=C["red"],
        )
        self.lbl_ai_status.pack(anchor="w", padx=12)

        self.lbl_ai_model = ctk.CTkLabel(
            ai,
            text="Modelo: —",
            font=FT["small"],
            text_color=C["text2"],
        )
        self.lbl_ai_model.pack(anchor="w", padx=12, pady=(0, 10))

        voice = HUDFrame(rp)
        voice.grid(row=2, column=0, padx=10, pady=6, sticky="ew")
        SectionHeader(voice, "MODO VOZ").pack(fill="x", padx=10, pady=(10, 6))

        self.lbl_voice_state = ctk.CTkLabel(
            voice,
            text="🔴 DESATIVADO",
            font=FT["medium"],
            text_color=C["muted"],
        )
        self.lbl_voice_state.pack(anchor="w", padx=12, pady=(0, 6))

        self.btn_voice_mode = HUDButton(
            voice,
            text="◉ ATIVAR MODO VOZ",
            height=32,
            command=self._toggle_voice_mode,
        )
        self.btn_voice_mode.pack(fill="x", padx=10, pady=(0, 8))

        ctk.CTkLabel(
            voice,
            text='Diga "Jarvis" para ativar',
            font=FT["small"],
            text_color=C["muted"],
        ).pack(anchor="w", padx=12, pady=(0, 10))

        SectionHeader(rp, "LOG DE VOZ").grid(row=3, column=0, padx=10, pady=(10, 4), sticky="ew")

        self.voice_log_scroll = ctk.CTkScrollableFrame(
            rp,
            height=135,
            fg_color="transparent",
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["cyan_dim"],
        )
        self.voice_log_scroll.grid(row=4, column=0, padx=6, pady=(0, 8), sticky="ew")
        self.voice_log_scroll.grid_columnconfigure(0, weight=1)

        SectionHeader(rp, "AÇÕES RECENTES").grid(row=5, column=0, padx=10, pady=(6, 4), sticky="new")

        self.tasks_scroll = ctk.CTkScrollableFrame(
            rp,
            fg_color="transparent",
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["cyan_dim"],
        )
        self.tasks_scroll.grid(row=6, column=0, padx=6, pady=(0, 10), sticky="nsew")
        rp.grid_rowconfigure(6, weight=1)
        self.tasks_scroll.grid_columnconfigure(0, weight=1)

        self._refresh_tasks()

    # ────────────────────────────────────────────────────────────────────────
    # STATE
    # ────────────────────────────────────────────────────────────────────────

    def set_state(self, state: str, detail: str = ""):
        state = (state or "IDLE").upper()
        self._state = state
        if hasattr(self, "orb"):
            self.orb.set_state(state, detail)

    def set_action_status(self, message: str) -> None:
        clean = (message or "").replace("◈ Executando: ", "").replace("◈ ", "")
        self.after(0, lambda m=clean: self._apply_action_status(m))

    def _apply_action_status(self, message: str) -> None:
        self._exec_label = message[:50]
        self._think_tick = 0
        self.set_state("EXECUTING", self._exec_label)

    # ────────────────────────────────────────────────────────────────────────
    # VOICE
    # ────────────────────────────────────────────────────────────────────────

    def _init_voice_engine(self):
        try:
            from audio import create_voice_engine

            self._voice_engine = create_voice_engine(
                process_fn=self.process_fn,
                on_state_change=self._on_voice_state_change,
                on_transcript=self._on_voice_transcript,
            )
            self._voice_engine.start()
        except Exception:
            self._voice_engine = None

    def _toggle_voice_mode(self):
        if self._voice_engine is None:
            self.lbl_thinking.configure(text="VoiceEngine indisponível.")
            self.after(2500, lambda: self.lbl_thinking.configure(text=""))
            return

        self._voice_active = not self._voice_active
        self._voice_engine.set_enabled(self._voice_active)

        if self._voice_active:
            self.btn_voice_mode.configure(
                text="◉ DESATIVAR MODO VOZ",
                fg_color=C["blue"],
                text_color=C["text"],
                border_color=C["cyan"],
            )
            self.lbl_voice_state.configure(text="🔴 AGUARDANDO ATIVAÇÃO", text_color=C["muted"])
            self.set_state("IDLE", 'DIGA "JARVIS" PARA ATIVAR')
        else:
            self.btn_voice_mode.configure(
                text="◉ ATIVAR MODO VOZ",
                fg_color=C["card"],
                text_color=C["cyan"],
                border_color=C["border"],
            )
            self.lbl_voice_state.configure(text="🔴 DESATIVADO", text_color=C["muted"])
            self.set_state("IDLE", "SISTEMA PRONTO")
            self.lbl_thinking.configure(text="")

    def _on_voice_state_change(self, state):
        try:
            from audio import VoiceState

            info = VOICE_STATE_UI.get(state, ("🔴", str(state), C["muted"]))
            emoji, label, color = info

            def update():
                if not self._voice_active:
                    return

                self.lbl_voice_state.configure(text=f"{emoji} {label}", text_color=color)

                if state == VoiceState.IDLE:
                    self.set_state("IDLE", "AGUARDANDO ATIVAÇÃO")
                    self.lbl_thinking.configure(text="")
                elif state == VoiceState.LISTENING:
                    self.set_state("LISTENING", "OUVINDO COMANDO")
                    self.lbl_thinking.configure(text="🎙 Ouvindo…", text_color=C["amber"])
                elif state == VoiceState.PROCESSING:
                    self.set_state("THINKING", "PROCESSANDO VOZ")
                    self.lbl_thinking.configure(text="🔵 Processando…", text_color=C["cyan"])
                elif state == VoiceState.SPEAKING:
                    self.set_state("SPEAKING", "RESPONDENDO")
                    self.lbl_thinking.configure(text="🟢 Respondendo…", text_color=C["green"])

            self.after(0, update)
        except Exception:
            pass

    def _on_voice_transcript(self, role: str, text: str):
        ts = datetime.now().strftime("%H:%M")

        def update():
            self._add_bubble(text, role, ts)
            self._scroll_bottom()
            self._load_sessions()
            self._add_voice_log(role, text, ts)

        self.after(0, update)

    def _add_voice_log(self, role: str, text: str, ts: str):
        self._voice_log.insert(0, (ts, role, text))
        self._voice_log = self._voice_log[:25]

        for w in self.voice_log_scroll.winfo_children():
            w.destroy()

        for i, (t, r, txt) in enumerate(self._voice_log):
            icon = "🎤" if r == "user" else "◈"
            color = C["user"] if r == "user" else C["cyan"]

            row = ctk.CTkFrame(self.voice_log_scroll, fg_color="transparent")
            row.grid(row=i, column=0, padx=4, pady=1, sticky="ew")

            ctk.CTkLabel(
                row,
                text=f"{icon} {t}",
                font=FT["small"],
                text_color=C["muted"],
                width=54,
                anchor="w",
            ).pack(side="left")

            ctk.CTkLabel(
                row,
                text=txt[:48] + ("…" if len(txt) > 48 else ""),
                font=FT["small"],
                text_color=color,
                wraplength=160,
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

    # ────────────────────────────────────────────────────────────────────────
    # SESSIONS
    # ────────────────────────────────────────────────────────────────────────

    def _load_sessions(self):
        for w in self.sessions_scroll.winfo_children():
            w.destroy()

        sessions = get_sessions()
        if not sessions:
            ctk.CTkLabel(
                self.sessions_scroll,
                text="Sem histórico.",
                font=FT["small"],
                text_color=C["muted"],
            ).grid(row=0, column=0, padx=8, pady=8)
            return

        for i, s in enumerate(sessions[:60]):
            HUDButton(
                self.sessions_scroll,
                text=f"  {s.get('title', 'Conversa')[:28]}",
                anchor="w",
                height=30,
                command=lambda _id=s["id"], _t=s.get("title", "")[:28]: self._load_session(_id, _t),
            ).grid(row=i, column=0, padx=4, pady=2, sticky="ew")

    def _new_session(self):
        if self.new_session_fn:
            self.new_session_fn()
        self._clear_chat()
        self.lbl_session.configure(text="Nova Conversa")
        self._load_sessions()
        self._show_welcome()
        self.entry.focus()

    def _load_session(self, sid: str, title: str):
        self._clear_chat()
        self.lbl_session.configure(text=title or "Conversa")
        for msg in get_session_messages(sid):
            self._add_bubble(
                msg.get("content", ""),
                msg.get("role", "user"),
                msg.get("ts", ""),
            )
        self._scroll_bottom()

    # ────────────────────────────────────────────────────────────────────────
    # CHAT
    # ────────────────────────────────────────────────────────────────────────

    def _clear_chat(self):
        for w in self.chat_area.winfo_children():
            w.destroy()

    def _show_welcome(self):
        frame = ctk.CTkFrame(self.chat_area, fg_color="transparent")
        frame.grid(row=0, column=0, padx=40, pady=34, sticky="ew")

        ctk.CTkLabel(
            frame,
            text="◈ J.A.R.V.I.S ONLINE",
            font=FT["title"],
            text_color=C["cyan"],
        ).pack()

        ctk.CTkLabel(
            frame,
            text="Sistema de agente pessoal com automação, código, navegador e voz.",
            font=FT["small"],
            text_color=C["text2"],
        ).pack(pady=(4, 18))

        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack()

        suggestions = [
            ("🌐 Browser", "abra google.com no navegador"),
            ("💻 Código", "construa um programa python que gera senhas seguras e execute"),
            ("🖱 PC", "pressione ctrl+l"),
            ("📸 Tela", "o que tem na tela?"),
            ("🎵 App", "abre o spotify"),
        ]

        for label, cmd in suggestions:
            HUDButton(
                row,
                text=label,
                width=110,
                height=32,
                command=lambda c=cmd: self._send_text(c),
            ).pack(side="left", padx=4)

        self.set_state("IDLE", "SISTEMA PRONTO")

    def _add_bubble(self, text: str, role: str, ts: str = ""):
        row = self.chat_area.grid_size()[1]
        MessageBubble(self.chat_area, text, role, ts, row=row)

    def _scroll_bottom(self):
        self.after(100, lambda: self.chat_area._parent_canvas.yview_moveto(1.0))

    # ────────────────────────────────────────────────────────────────────────
    # SEND / PROCESS
    # ────────────────────────────────────────────────────────────────────────

    def _send(self):
        text = self.entry.get().strip()
        if not text or self._processing:
            return
        self.entry.delete(0, "end")
        self._send_text(text)

    def _send_text(self, text: str):
        if self._processing:
            return

        if len(text) > 6000:
            text = text[:6000]

        children = self.chat_area.winfo_children()
        if len(children) == 1 and isinstance(children[0], ctk.CTkFrame):
            children[0].destroy()

        ts = datetime.now().strftime("%H:%M")
        self._add_bubble(text, "user", ts)
        self._scroll_bottom()
        self._load_sessions()

        self._set_processing(True)
        self._start_thinking()
        threading.Thread(target=self._bg_process, args=(text,), daemon=True).start()

    def _bg_process(self, text: str):
        try:
            result = self.process_fn(text)
        except Exception as e:
            result = f"✗ Erro interno: {e}"
        self.after(0, lambda: self._on_result(result))

    def _on_result(self, result: str):
        self._stop_thinking()
        self._set_processing(False)

        ts = datetime.now().strftime("%H:%M")
        self._add_bubble(result, "assistant", ts)
        self._scroll_bottom()
        self._load_sessions()
        self._add_task(result.split("\n")[0][:55])

        def safe_speak():
            try:
                self.after(0, lambda: self.set_state("SPEAKING", "RESPONDENDO"))
                self.speak_fn(result)
            except Exception as e:
                print("Erro TTS:", e)
            finally:
                self.after(0, lambda: self.set_state("IDLE", "SISTEMA PRONTO"))

        threading.Thread(target=safe_speak, daemon=True).start()

    def _set_processing(self, state: bool):
        self._processing = state
        self.btn_send.configure(
            state="disabled" if state else "normal",
            text="…" if state else "SEND ▸",
        )

    _THINK_FRAMES = [
        "◈ Processando ·",
        "◈ Processando ··",
        "◈ Processando ···",
        "◈ Consultando IA…",
        "◈ Analisando sistema…",
    ]

    _EXEC_FRAMES = [
        "⚙ Executando ·",
        "⚙ Executando ··",
        "⚙ Executando ···",
    ]

    def _start_thinking(self):
        self._think_tick = 0
        self._exec_label = ""
        self.set_state("THINKING", "CONSULTANDO IA")
        self._animate_status()

    def _animate_status(self):
        if not self._processing:
            return

        if self._exec_label:
            frame = self._EXEC_FRAMES[self._think_tick % len(self._EXEC_FRAMES)]
            self.lbl_thinking.configure(
                text=f"{frame} {self._exec_label[:40]}",
                text_color=C["cyan"],
            )
        else:
            frame = self._THINK_FRAMES[self._think_tick % len(self._THINK_FRAMES)]
            self.lbl_thinking.configure(text=frame, text_color=C["amber"])

        self._think_tick += 1
        self._think_job = self.after(360, self._animate_status)

    def _stop_thinking(self):
        if self._think_job:
            self.after_cancel(self._think_job)
            self._think_job = None
        self._exec_label = ""
        if not self._voice_active:
            self.lbl_thinking.configure(text="")
        self.set_state("IDLE", "SISTEMA PRONTO")

    # ────────────────────────────────────────────────────────────────────────
    # MANUAL VOICE BUTTON
    # ────────────────────────────────────────────────────────────────────────

    def _toggle_voice(self):
        if self._listening or self._processing:
            return

        self._listening = True
        self.btn_mic.configure(text="⏹", text_color=C["amber"])
        self.lbl_thinking.configure(text="🎙 Ouvindo…", text_color=C["amber"])
        self.set_state("LISTENING", "OUVINDO MICROFONE")

        threading.Thread(target=self._listen_bg, daemon=True).start()

    def _listen_bg(self):
        try:
            text = self.listen_fn()
        except Exception:
            text = ""
        self.after(0, lambda: self._on_voice_done(text))

    def _on_voice_done(self, text: str):
        self._listening = False
        self.btn_mic.configure(text="🎙", text_color=C["cyan"])

        if text:
            self._send_text(text)
        else:
            self.lbl_thinking.configure(text="Fala não reconhecida.")
            self.set_state("IDLE", "FALA NÃO RECONHECIDA")
            self.after(2200, lambda: self.lbl_thinking.configure(text=""))

    # ────────────────────────────────────────────────────────────────────────
    # FILE / TASKS / SYSTEM
    # ────────────────────────────────────────────────────────────────────────

    def _pick_file(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Suportados", "*.txt *.pdf *.docx *.py *.js *.json *.md *.cpp *.c *.html *.css"),
                ("Todos", "*.*"),
            ]
        )
        if path:
            self._send_text(f'ler arquivo "{path}"')

    def _add_task(self, text: str):
        self._tasks.insert(0, (datetime.now().strftime("%H:%M"), text))
        self._tasks = self._tasks[:25]
        self._refresh_tasks()

    def _refresh_tasks(self):
        for w in self.tasks_scroll.winfo_children():
            w.destroy()

        if not self._tasks:
            ctk.CTkLabel(
                self.tasks_scroll,
                text="Nenhuma ação ainda.",
                font=FT["small"],
                text_color=C["muted"],
            ).grid(row=0, column=0, padx=8, pady=8, sticky="w")
            return

        for i, (ts, txt) in enumerate(self._tasks):
            row = ctk.CTkFrame(self.tasks_scroll, fg_color="transparent")
            row.grid(row=i, column=0, padx=4, pady=2, sticky="ew")

            ctk.CTkLabel(
                row,
                text=ts,
                font=FT["small"],
                text_color=C["muted"],
                width=38,
                anchor="w",
            ).pack(side="left")

            ctk.CTkLabel(
                row,
                text=txt,
                font=FT["small"],
                text_color=C["text2"],
                wraplength=165,
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

    def _start_system_monitor(self):
        threading.Thread(target=self._monitor_loop, daemon=True).start()

    def _monitor_loop(self):
        try:
            import psutil
        except ImportError:
            return

        while True:
            try:
                cpu = psutil.cpu_percent(interval=1)
                ram = psutil.virtual_memory().percent
                disk = psutil.disk_usage(os.path.expanduser("~")).percent
                self.after(0, lambda c=cpu, r=ram, d=disk: self._update_gauges(c, r, d))
            except Exception:
                pass
            time.sleep(2)

    def _update_gauges(self, cpu, ram, disk):
        self.cpu_bar.update(cpu)
        self.ram_bar.update(ram)
        self.disk_bar.update(disk)

    def _async_status(self):
        threading.Thread(target=self._check_status, daemon=True).start()

    def _check_status(self):
        try:
            from ai import use_gpt, current_model
            from memory import memory_count

            online = use_gpt()
            model = current_model()
            count = memory_count()

            self.after(0, lambda: self._apply_status(online, model, count))
        except Exception:
            pass

        self.after(30000, self._async_status)

    def _apply_status(self, online: bool, model: str, count: int):
        local = "ollama" in model.lower()
        if local:
            status_text, status_color = "● LOCAL", C["cyan"]
        elif online:
            status_text, status_color = "● ONLINE", C["green"]
        else:
            status_text, status_color = "● OFFLINE", C["red"]
        self.lbl_ai_status.configure(text=status_text, text_color=status_color)
        self.lbl_ai_model.configure(text=f"Modelo: {model}")
        self.lbl_model.configure(
            text=f"{'◉' if (local or online) else '○'} {model}",
            text_color=C["green"] if (local or online) else C["muted"],
        )
        self.lbl_mem.configure(text=f"◎ Memórias: {count}")