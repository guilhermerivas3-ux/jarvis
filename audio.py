"""
audio.py — Sistema de Áudio do Jarvis v3.5
───────────────────────────────────────────
MODO VOZ ESTILO ALEXA:
  IDLE → (ouve "Jarvis") → LISTENING → PROCESSING → SPEAKING → IDLE

STT  : OpenAI Whisper via sounddevice (sem PyAudio)
TTS  : OpenAI TTS (gpt-4o-mini-tts, voz "onyx") — fallback: pyttsx3
WAKE : Detecção por Whisper + keywords em português/inglês

Thread-safe. Não trava a UI. Callbacks para atualizar interface.
"""

import io
import os
import logging
import threading
import queue
import time
import tempfile
from enum import Enum, auto
from typing import Callable, Optional

log = logging.getLogger("jarvis.audio")

# ═══════════════════════════════════════════════════════════════════════════════
# ESTADOS DO SISTEMA DE VOZ
# ═══════════════════════════════════════════════════════════════════════════════

class VoiceState(Enum):
    IDLE       = auto()   # aguardando wake word
    LISTENING  = auto()   # ouvindo comando após wake word
    PROCESSING = auto()   # processando com IA
    SPEAKING   = auto()   # respondendo em voz

# Palavras que ativam o Jarvis
WAKE_WORDS = {
    "jarvis", "jarvis!", "jarvis,", "jarvis.",
    "ei jarvis", "hey jarvis", "oi jarvis",
    "olá jarvis", "ok jarvis", "e jarvis",
}

# ═══════════════════════════════════════════════════════════════════════════════
# TTS — OpenAI TTS (principal) + pyttsx3 (fallback offline)
# ═══════════════════════════════════════════════════════════════════════════════

_tts_queue:  queue.Queue = queue.Queue()
_tts_thread: Optional[threading.Thread] = None
_tts_lock    = threading.Lock()

_pyttsx3_engine = None
_pyttsx3_ready  = False
_openai_tts_ok  = False
_openai_key     = os.environ.get("OPENAI_API_KEY", "").strip()


def _probe_openai_tts() -> bool:
    global _openai_tts_ok
    try:
        from openai import OpenAI  # noqa
        _openai_tts_ok = bool(_openai_key)
    except ImportError:
        _openai_tts_ok = False
    return _openai_tts_ok


def _init_pyttsx3():
    global _pyttsx3_engine, _pyttsx3_ready
    try:
        import pyttsx3
        _pyttsx3_engine = pyttsx3.init()
        _pyttsx3_engine.setProperty("rate", 165)
        _pyttsx3_engine.setProperty("volume", 0.92)
        voices = _pyttsx3_engine.getProperty("voices") or []
        pt = next(
            (v for v in voices
             if any(x in v.id.lower() for x in ["pt", "brasil", "portuguese", "brazil"])),
            None,
        )
        if pt:
            _pyttsx3_engine.setProperty("voice", pt.id)
            log.info("Voz pyttsx3: %s", getattr(pt, "name", pt.id))
        _pyttsx3_ready = True
        log.info("pyttsx3 (fallback TTS) pronto.")
    except Exception as e:
        log.warning("pyttsx3 indisponível: %s", e)


def _speak_openai(text: str) -> bool:
    """Gera e toca áudio via OpenAI TTS. Retorna True se OK."""
    if not _openai_tts_ok or not _openai_key:
        return False
    try:
        from openai import OpenAI
        import sounddevice as sd
        import numpy as np

        client = OpenAI(api_key=_openai_key)

        # Gera MP3 em memória
        with client.audio.speech.with_streaming_response.create(
            model="gpt-4o-mini-tts",
            voice="onyx",
            input=text[:4096],
            response_format="mp3",
        ) as resp:
            mp3_bytes = resp.read()

        # Decodifica MP3 → PCM
        try:
            from pydub import AudioSegment
            seg  = AudioSegment.from_mp3(io.BytesIO(mp3_bytes))
            pcm  = np.array(seg.get_array_of_samples(), dtype=np.float32) / (2 ** 15)
            rate = seg.frame_rate
            if seg.channels == 2:
                pcm = pcm.reshape(-1, 2)
        except ImportError:
            # fallback via soundfile + arquivo temp
            import soundfile as sf
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                tmp.write(mp3_bytes)
                tp = tmp.name
            pcm, rate = sf.read(tp, dtype="float32")
            os.unlink(tp)

        sd.play(pcm, samplerate=rate, blocking=True)
        return True

    except Exception as e:
        log.warning("OpenAI TTS erro: %s", e)
        return False


def _speak_pyttsx3(text: str) -> None:
    if not _pyttsx3_ready or not _pyttsx3_engine:
        return
    try:
        _pyttsx3_engine.say(text)
        _pyttsx3_engine.runAndWait()
    except Exception as e:
        log.error("pyttsx3 speak erro: %s", e)


def _tts_worker():
    _probe_openai_tts()
    _init_pyttsx3()
    log.info("Thread TTS iniciada.")
    while True:
        text = _tts_queue.get()
        if text is None:
            break
        if not text.strip():
            _tts_queue.task_done()
            continue
        # Limpa markdown para fala
        clean = (text.replace("**", "").replace("*", "")
                     .replace("✓", "").replace("✗", "")
                     .replace("→", "").replace("◈", "Jarvis")
                     .replace("#", ""))
        clean = clean[:700]
        if not _speak_openai(clean):
            _speak_pyttsx3(clean)
        _tts_queue.task_done()


def start_tts() -> None:
    global _tts_thread
    with _tts_lock:
        if _tts_thread is None or not _tts_thread.is_alive():
            _tts_thread = threading.Thread(
                target=_tts_worker, daemon=True, name="jarvis-tts")
            _tts_thread.start()


def speak(text: str) -> None:
    """Enfileira texto para fala (não bloqueia a UI)."""
    if text and text.strip():
        start_tts()
        _tts_queue.put(text)


def stop_speaking() -> None:
    """Limpa fila e tenta parar o pyttsx3."""
    while not _tts_queue.empty():
        try: _tts_queue.get_nowait()
        except Exception: break
    if _pyttsx3_ready and _pyttsx3_engine:
        try: _pyttsx3_engine.stop()
        except Exception: pass


def is_tts_available() -> bool:
    return _openai_tts_ok or _pyttsx3_ready


# ═══════════════════════════════════════════════════════════════════════════════
# STT — OpenAI Whisper via sounddevice (sem PyAudio)
# ═══════════════════════════════════════════════════════════════════════════════

_sd_available = False
try:
    import sounddevice as _sd_probe
    _sd_available = True
    del _sd_probe
    log.info("sounddevice disponível.")
except ImportError:
    log.warning("sounddevice não instalado: pip install sounddevice")

_whisper_ok = True  # STT local via faster-whisper (offline)

try:
    import stt_local as _stt_local
    if not _stt_local.is_available():
        _whisper_ok = bool(_openai_key)
except Exception:
    _whisper_ok = bool(_openai_key)

SAMPLE_RATE = 16000   # Hz ideal para Whisper
CHUNK_SECS  = 0.1     # tamanho do chunk
MAX_SILENCE = 1.8     # segundos de silêncio antes de cortar
MAX_RECORD  = 15.0    # duração máxima de fala
SILENCE_RMS = 0.008   # threshold de energia para silêncio


def _record_until_silence(
    max_secs: float = MAX_RECORD,
    silence_secs: float = MAX_SILENCE,
    on_start: Optional[Callable] = None,
) -> Optional[bytes]:
    """Grava até silêncio ou limite. Retorna bytes WAV ou None."""
    if not _sd_available:
        return None

    import sounddevice as sd
    import numpy as np

    frames      = []
    silent_time = 0.0
    total_time  = 0.0
    chunk_size  = int(SAMPLE_RATE * CHUNK_SECS)
    started     = False

    if on_start:
        on_start()

    try:
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                            dtype="float32", blocksize=chunk_size) as stream:
            while total_time < max_secs:
                chunk, _ = stream.read(chunk_size)
                rms = float(np.sqrt(np.mean(chunk ** 2)))
                frames.append(chunk.copy())
                total_time += CHUNK_SECS

                if rms < SILENCE_RMS:
                    silent_time += CHUNK_SECS
                    if started and silent_time >= silence_secs:
                        break
                else:
                    silent_time = 0.0
                    started = True
    except Exception as e:
        log.error("Captura de áudio erro: %s", e)
        return None

    if not frames or not started:
        return None

    # Converte para WAV
    try:
        import wave
        audio      = np.concatenate(frames, axis=0).flatten()
        audio_i16  = (audio * 32767).astype(np.int16)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(audio_i16.tobytes())
        return buf.getvalue()
    except Exception as e:
        log.error("Conversão WAV erro: %s", e)
        return None


def _transcribe(wav_bytes: bytes) -> str:
    """Transcreve WAV com Whisper LOCAL (faster-whisper). Vazio em falha."""
    if not _whisper_ok or not wav_bytes:
        return ""

    # 1. STT local (offline, gratis)
    try:
        import stt_local
        if stt_local.is_available():
            text = stt_local.transcribe_wav(wav_bytes, language="pt")
            if text:
                return text
    except Exception as e:
        log.warning("STT local falhou (%s) - tentando API", e)

    # 2. Fallback: API (apenas se houver key valida)
    if not _openai_key:
        return ""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=_openai_key)
        buf = io.BytesIO(wav_bytes)
        buf.name = "audio.wav"
        result = client.audio.transcriptions.create(
            model="whisper-1",
            file=buf,
            language="pt",
            response_format="text",
        )
        text = (result or "").strip()
        if text:
            log.info("Whisper API STT: %s", text)
        return text
    except Exception as e:
        log.warning("Whisper transcricao API erro: %s", e)
        return ""


def _contains_wake_word(text: str) -> bool:
    low = text.lower().strip()
    return any(ww in low for ww in WAKE_WORDS)


def listen_once(
    language: str = "pt-BR",
    timeout: int = 6,
    phrase_limit: int = 15,
    on_start: Optional[Callable] = None,
    on_done: Optional[Callable] = None,
) -> str:
    """
    Captura UMA fala e retorna texto transcrito.
    API compatível com versão anterior (mesmos parâmetros).
    Usa sounddevice + Whisper. Sem PyAudio.
    """
    wav = _record_until_silence(
        max_secs=float(phrase_limit),
        silence_secs=1.5,
        on_start=on_start,
    )
    if on_done:
        on_done()
    return _transcribe(wav) if wav else ""


def is_stt_available() -> bool:
    return _sd_available and _whisper_ok


# ═══════════════════════════════════════════════════════════════════════════════
# VOICE ENGINE — loop estilo Alexa
# ═══════════════════════════════════════════════════════════════════════════════

class VoiceEngine:
    """
    Loop contínuo de escuta com wake word.

    Fluxo:
      IDLE ──(wake word)──► LISTENING ──(comando)──► PROCESSING ──► SPEAKING
       ▲                                                                 │
       └─────────────────────────────────────────────────────────────────┘

    Callbacks:
      on_state_change(VoiceState)  → atualiza indicadores na UI
      on_transcript(role, text)    → exibe no chat ("user" | "jarvis")
    """

    def __init__(
        self,
        process_fn: Callable[[str], str],
        on_state_change: Optional[Callable[[VoiceState], None]] = None,
        on_transcript: Optional[Callable[[str, str], None]] = None,
    ):
        self.process_fn      = process_fn
        self.on_state_change = on_state_change
        self.on_transcript   = on_transcript

        self._state    = VoiceState.IDLE
        self._enabled  = False
        self._stop_evt = threading.Event()
        self._thread:  Optional[threading.Thread] = None

    # ── API pública ───────────────────────────────────────────────────────────

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_evt.clear()
        self._enabled = True
        self._thread  = threading.Thread(
            target=self._loop, daemon=True, name="jarvis-voice-engine")
        self._thread.start()
        log.info("VoiceEngine iniciado.")

    def stop(self) -> None:
        self._stop_evt.set()
        self._enabled = False
        self._set_state(VoiceState.IDLE)
        log.info("VoiceEngine parado.")

    def set_enabled(self, enabled: bool) -> None:
        """Liga/desliga sem parar a thread (útil para botão na UI)."""
        self._enabled = enabled
        if not enabled:
            self._set_state(VoiceState.IDLE)

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def state(self) -> VoiceState:
        return self._state

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    # ── Loop principal ────────────────────────────────────────────────────────

    def _loop(self) -> None:
        log.info("Loop de voz ativo — aguardando wake word 'Jarvis'…")

        while not self._stop_evt.is_set():

            # Pausa se desativado
            if not self._enabled:
                time.sleep(0.3)
                continue

            # Verifica hardware
            if not _sd_available:
                log.warning("sounddevice indisponível — aguardando 10s…")
                time.sleep(10)
                continue

            # ── FASE 1: escuta curta para detectar wake word ───────────────
            self._set_state(VoiceState.IDLE)
            wake_wav = _record_until_silence(max_secs=4.0, silence_secs=0.9)

            if self._stop_evt.is_set():
                break
            if not wake_wav:
                continue

            wake_text = _transcribe(wake_wav)
            if not wake_text or not _contains_wake_word(wake_text):
                log.debug("Sem wake word: '%s'", wake_text)
                continue

            # ── FASE 2: wake word! ouve o comando ─────────────────────────
            log.info("WAKE WORD detectada: '%s'", wake_text)
            self._set_state(VoiceState.LISTENING)
            speak("Sim?")          # feedback sonoro imediato

            cmd_wav = _record_until_silence(
                max_secs=MAX_RECORD,
                silence_secs=MAX_SILENCE,
            )

            if self._stop_evt.is_set():
                break

            if not cmd_wav:
                speak("Não ouvi nada. Tente novamente.")
                continue

            command = _transcribe(cmd_wav)

            if not command or len(command.strip()) < 2:
                speak("Não entendi. Pode repetir?")
                continue

            log.info("Comando de voz: '%s'", command)
            if self.on_transcript:
                self.on_transcript("user", command)

            # ── FASE 3: processa ───────────────────────────────────────────
            self._set_state(VoiceState.PROCESSING)
            try:
                result = self.process_fn(command)
            except Exception as e:
                result = f"Erro ao processar: {e}"
                log.error("VoiceEngine process_fn erro: %s", e)

            if self.on_transcript:
                self.on_transcript("jarvis", result)

            # ── FASE 4: responde em voz ────────────────────────────────────
            self._set_state(VoiceState.SPEAKING)
            speak(result)

            # Aguarda TTS (estimativa por palavras)
            est = max(2.0, len(result.split()) * 0.5)
            time.sleep(min(est, 12.0))

            # Volta ao início
            # (o loop volta para IDLE automaticamente na próxima iteração)

    def _set_state(self, new: VoiceState) -> None:
        if self._state == new:
            return
        self._state = new
        log.info("VoiceState → %s", new.name)
        if self.on_state_change:
            try:
                self.on_state_change(new)
            except Exception as e:
                log.warning("on_state_change callback erro: %s", e)


# ═══════════════════════════════════════════════════════════════════════════════
# SINGLETON GLOBAL
# ═══════════════════════════════════════════════════════════════════════════════

_voice_engine: Optional[VoiceEngine] = None


def create_voice_engine(
    process_fn: Callable,
    on_state_change: Optional[Callable] = None,
    on_transcript: Optional[Callable] = None,
) -> VoiceEngine:
    global _voice_engine
    _voice_engine = VoiceEngine(
        process_fn=process_fn,
        on_state_change=on_state_change,
        on_transcript=on_transcript,
    )
    return _voice_engine


def get_voice_engine() -> Optional[VoiceEngine]:
    return _voice_engine
