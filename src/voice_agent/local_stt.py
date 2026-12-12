"""Bounded Whisper decoding for short Vietnamese question turns."""

from __future__ import annotations

import asyncio

import numpy as np
from loguru import logger
from pipecat.frames.frames import ErrorFrame, TranscriptionFrame
from pipecat.services.whisper.stt import WhisperSTTService
from pipecat.utils.time import time_now_iso8601


class LocalWhisperSTTService(WhisperSTTService):
    """Keep Pipecat's segmentation; avoid repeated temperature fallback on CPU."""

    def __init__(self, *, beam_size: int = 1, **kwargs):
        super().__init__(**kwargs)
        self.beam_size = beam_size

    async def run_stt(self, audio: bytes):
        if self._model is None:
            yield ErrorFrame(error="Chưa tải được mô hình nhận dạng")
            return
        pcm = np.frombuffer(audio, dtype=np.int16).astype(np.float32) / 32768.0
        settings = self._settings

        def decode():
            segments, _ = self._model.transcribe(
                pcm, language=str(settings.language), initial_prompt=settings.initial_prompt,
                beam_size=self.beam_size, best_of=1, temperature=0.0,
                condition_on_previous_text=False,
            )
            return list(segments)

        await self.start_processing_metrics()
        try:
            segments = await asyncio.to_thread(decode)
            kept = [s for s in segments if s.no_speech_prob < settings.no_speech_prob]
            logger.debug("Local STT segments={} accepted={} beam={}",
                         len(segments), len(kept), self.beam_size)
            text = " ".join(s.text.strip() for s in kept).strip()
            if text:
                await self._handle_transcription(text, True, settings.language)
                yield TranscriptionFrame(
                    text, self._user_id, time_now_iso8601(), settings.language, finalized=True
                )
            else:
                yield ErrorFrame(error="Chưa nhận dạng rõ câu nói; vui lòng nói lại")
        except Exception as exc:
            yield ErrorFrame(error=f"Không nhận dạng được âm thanh: {type(exc).__name__}")
        finally:
            await self.stop_processing_metrics()
