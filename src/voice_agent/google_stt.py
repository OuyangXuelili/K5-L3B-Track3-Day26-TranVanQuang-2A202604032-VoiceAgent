"""Vietnamese Web Speech recognition over HTTPS for low-memory lab machines."""

from __future__ import annotations

import asyncio

from loguru import logger
from pipecat.frames.frames import ErrorFrame, TranscriptionFrame
from pipecat.services.settings import STTSettings
from pipecat.services.stt_service import SegmentedSTTService
from pipecat.transcriptions.language import Language
from pipecat.utils.time import time_now_iso8601


class GoogleSTTService(SegmentedSTTService):
    def __init__(self, *, language: str = "vi", **kwargs):
        super().__init__(
            ttfs_p99_latency=15.0,
            settings=STTSettings(model="google-web-speech", language=language),
            **kwargs,
        )
        self.language = language

    @property
    def wants_wav_segments(self):
        return False

    @property
    def segment_sample_rate(self):
        return 16000

    async def run_stt(self, audio: bytes):
        import speech_recognition as sr

        def recognize():
            recognizer = sr.Recognizer()
            recognizer.operation_timeout = 15
            return recognizer.recognize_google(
                sr.AudioData(audio, 16000, 2),
                language="vi-VN" if self.language == "vi" else self.language,
                endpoint="https://www.google.com/speech-api/v2/recognize",
            )

        await self.start_processing_metrics()
        try:
            logger.debug("Google STT starts: {} PCM bytes", len(audio))
            text = await asyncio.to_thread(recognize)
            logger.debug("Google STT returned {} characters", len(text))
            if text.strip():
                yield TranscriptionFrame(
                    text, self._user_id, time_now_iso8601(), Language(self.language), finalized=True
                )
        except sr.UnknownValueError:
            yield ErrorFrame(error="Chưa nhận dạng rõ câu nói; vui lòng nói lại")
        except Exception as exc:
            yield ErrorFrame(error=f"Không nhận dạng được âm thanh: {type(exc).__name__}")
        finally:
            await self.stop_processing_metrics()
