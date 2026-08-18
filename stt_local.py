"""
stt_local.py - Transcricao local com faster-whisper (offline, gratis)

Substitui a API de transcricao (que apontava para DeepSeek e retornava 404).
O modelo e baixado do HuggingFace na primeira execucao (~460MB, modelo small).
Roda na GPU (CUDA) quando disponivel, senao CPU.
"""
import io
import logging

log = logging.getLogger("jarvis.stt_local")

MODEL_SIZE = "small"  # small = bom equilibrio qualidade/velocidade
_model = None


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        log.info("Carregando faster-whisper [%s] (primeira vez baixa ~460MB)...", MODEL_SIZE)
        # CPU + int8: sem dependencia CUDA (cublas nao instalado no sistema)
        _model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
        log.info("Modelo STT local pronto (CPU/int8).")
    return _model


def is_available() -> bool:
    """True se o faster-whisper estiver instalado."""
    try:
        import faster_whisper  # noqa: F401
        return True
    except Exception:
        return False


def transcribe_wav(wav_bytes: bytes, language: str = "pt") -> str:
    """Transcreve bytes WAV (16kHz mono) com whisper local. Nunca lanca excecao."""
    if not wav_bytes:
        return ""
    try:
        import wave
        import numpy as np

        buf = io.BytesIO(wav_bytes)
        with wave.open(buf, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            sr = wf.getframerate()

        audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0
        if sr != 16000:
            # resample simples para 16k se necessario
            import numpy as np2
            old_len = len(audio)
            new_len = int(old_len * 16000 / sr)
            audio = np2.interp(
                np2.linspace(0, old_len - 1, new_len), np2.arange(old_len), audio
            ).astype(np2.float32)

        model = _get_model()
        segments, _info = model.transcribe(audio, language=language, beam_size=3)
        text = " ".join(s.text.strip() for s in segments).strip()
        if text:
            log.info("STT local: %s", text[:120])
        return text
    except Exception as e:
        log.warning("STT local erro: %s", e)
        return ""
