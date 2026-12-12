"""Vietnamese speech adapters producing Pipecat PCM frames."""

from __future__ import annotations

import asyncio
import io
from collections.abc import AsyncGenerator

import av
from pipecat.frames.frames import ErrorFrame, Frame, TTSAudioRawFrame
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService


class EdgeTTSService(TTSService):
    def __init__(self, *, voice: str, speed: float = 1.0, **kwargs):
        super().__init__(
            sample_rate=24000,
            push_start_frame=True,
            push_stop_frames=True,
            settings=TTSSettings(model="edge-neural", voice=voice, language=None),
            **kwargs,
        )
        self.voice = voice
        self.rate = f"{round((speed - 1) * 100):+d}%"

    def can_generate_metrics(self) -> bool:
        return True

    async def _audio_chunks(self, text: str):
        import edge_tts

        for attempt in range(3):
            received = False
            try:
                speech = edge_tts.Communicate(
                    text, self.voice, rate=self.rate, receive_timeout=15, max_retries=0
                )
                async for part in speech.stream():
                    if part["type"] == "audio":
                        received = True
                        yield part["data"]
                if not received:
                    raise RuntimeError("empty speech stream")
                return
            except Exception:
                # Retrying after playback started would repeat spoken words.
                if received or attempt == 2:
                    raise
                await asyncio.sleep(0.5 * (attempt + 1))

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame | None, None]:
        decoder = av.CodecContext.create("mp3", "r")
        resampler = av.AudioResampler(format="s16", layout="mono", rate=self.sample_rate)
        try:
            await self.start_tts_usage_metrics(text)
            async for chunk in self._audio_chunks(text):
                for packet in decoder.parse(chunk):
                    for decoded in decoder.decode(packet):
                        for pcm in resampler.resample(decoded):
                            await self.stop_ttfb_metrics()
                            yield TTSAudioRawFrame(
                                pcm.to_ndarray().tobytes(),
                                self.sample_rate,
                                1,
                                context_id=context_id,
                            )
            for packet in decoder.parse(b""):
                for decoded in decoder.decode(packet):
                    for pcm in resampler.resample(decoded):
                        yield TTSAudioRawFrame(
                            pcm.to_ndarray().tobytes(),
                            self.sample_rate,
                            1,
                            context_id=context_id,
                        )
        except Exception as exc:
            # Do not expose upstream URLs or credentials to the client.
            yield ErrorFrame(error=f"Dịch vụ giọng đọc không phản hồi: {type(exc).__name__}")


class GoogleTTSService(TTSService):
    """Decode Google Translate speech into the same 24 kHz mono PCM contract."""

    def __init__(self, *, language: str = "vi", **kwargs):
        super().__init__(
            sample_rate=24000,
            push_start_frame=True,
            push_stop_frames=True,
            settings=TTSSettings(model="google-translate-tts", voice=language, language=None),
            **kwargs,
        )
        self.language = language

    def can_generate_metrics(self) -> bool:
        return True

    async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame | None, None]:
        from gtts import gTTS

        def synthesize():
            buffer = io.BytesIO()
            gTTS(text, lang=self.language, timeout=(5, 15)).write_to_fp(buffer)
            buffer.seek(0)
            return buffer

        try:
            await self.start_tts_usage_metrics(text)
            audio = await asyncio.to_thread(synthesize)
            resampler = av.AudioResampler(format="s16", layout="mono", rate=self.sample_rate)
            with av.open(audio) as container:
                for decoded in container.decode(audio=0):
                    for pcm in resampler.resample(decoded):
                        await self.stop_ttfb_metrics()
                        yield TTSAudioRawFrame(
                            pcm.to_ndarray().tobytes(), self.sample_rate, 1, context_id=context_id
                        )
                for pcm in resampler.resample(None):
                    yield TTSAudioRawFrame(
                        pcm.to_ndarray().tobytes(), self.sample_rate, 1, context_id=context_id
                    )
        except Exception as exc:
            yield ErrorFrame(error=f"Dịch vụ giọng đọc không phản hồi: {type(exc).__name__}")
