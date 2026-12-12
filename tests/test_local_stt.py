from types import SimpleNamespace

import numpy as np
import pytest
from pipecat.frames.frames import ErrorFrame, TranscriptionFrame
from pipecat.transcriptions.language import Language

from voice_agent.local_stt import LocalWhisperSTTService


@pytest.mark.asyncio
async def test_local_decoder_is_bounded_and_filters_silence(monkeypatch):
    class Model:
        supported_languages = ["vi"]

        def transcribe(self, pcm, **kwargs):
            assert pcm.dtype == np.float32
            assert kwargs["beam_size"] == 1 and kwargs["temperature"] == 0.0
            assert kwargs["condition_on_previous_text"] is False
            return iter(
                [
                    SimpleNamespace(text="Kiểm tra repo", no_speech_prob=0.1),
                    SimpleNamespace(text="nội dung không rõ", no_speech_prob=0.95),
                ]
            ), None

    monkeypatch.setattr(
        LocalWhisperSTTService, "_load", lambda self: setattr(self, "_model", Model())
    )
    service = LocalWhisperSTTService(
        beam_size=1,
        settings=LocalWhisperSTTService.Settings(
            model="small",
            language=Language.VI,
            no_speech_prob=0.6,
        ),
    )
    result = [f async for f in service.run_stt(np.zeros(320, dtype=np.int16).tobytes())]
    assert len(result) == 1 and isinstance(result[0], TranscriptionFrame)
    assert result[0].text == "Kiểm tra repo"
    assert result[0].finalized is True


@pytest.mark.asyncio
async def test_model_errors_are_sanitized(monkeypatch):
    class Broken:
        supported_languages = ["vi"]

        def transcribe(self, *args, **kwargs):
            raise RuntimeError("private-path-or-secret")

    monkeypatch.setattr(
        LocalWhisperSTTService, "_load", lambda self: setattr(self, "_model", Broken())
    )
    service = LocalWhisperSTTService(
        settings=LocalWhisperSTTService.Settings(model="small", language=Language.VI),
    )
    result = [f async for f in service.run_stt(np.zeros(320, dtype=np.int16).tobytes())]
    assert isinstance(result[0], ErrorFrame)
    assert "private-path" not in result[0].error
