import asyncio
import threading
import sounddevice as sd
import numpy as np
import websockets
import json
import os

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

RATE = 16000
CHUNK = 1024

class RealtimeVoice:
    def __init__(self, ui=None):
        self.ws = None
        self.loop = None
        self.ui = ui
        self.is_speaking = False

    async def connect(self):
        url = "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview"
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "OpenAI-Beta": "realtime=v1"
        }

        self.ws = await websockets.connect(url, extra_headers=headers)
        print("🔥 Conectado ao OpenAI Realtime")

    async def send_audio(self):
        def callback(indata, frames, time, status):
            if self.is_speaking:
                return

            audio_bytes = (indata * 32767).astype(np.int16).tobytes()

            asyncio.run_coroutine_threadsafe(
                self.ws.send(json.dumps({
                    "type": "input_audio_buffer.append",
                    "audio": audio_bytes.hex()
                })),
                self.loop
            )

        with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", callback=callback):
            while True:
                await asyncio.sleep(0.1)

    async def receive_audio(self):
        while True:
            msg = await self.ws.recv()
            data = json.loads(msg)

            if data.get("type") == "response.audio.delta":
                self.is_speaking = True
                audio_chunk = bytes.fromhex(data["delta"])

                sd.play(np.frombuffer(audio_chunk, dtype=np.int16), RATE, blocking=False)

            if data.get("type") == "response.done":
                self.is_speaking = False

    async def run(self):
        await self.connect()

        await asyncio.gather(
            self.send_audio(),
            self.receive_audio()
        )

    def start(self):
        def runner():
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            self.loop.run_until_complete(self.run())

        threading.Thread(target=runner, daemon=True).start()