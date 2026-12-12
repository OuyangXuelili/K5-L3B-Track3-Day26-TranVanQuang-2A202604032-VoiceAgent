import sys
from types import SimpleNamespace

import pytest
from pipecat.frames.frames import TranscriptionFrame

from voice_agent.google_stt import GoogleSTTService


@pytest.mark.asyncio
async def test_web_speech_uses_https_and_correct_pcm_contract(monkeypatch):
    class Recognizer:
        def recognize_google(self, audio, *, language, endpoint):
            assert audio == (b"\0\0" * 160, 16000, 2)
            assert language == "vi-VN" and endpoint.startswith("https://")
            return "Kiểm tra trạng thái repo"

    monkeypatch.setitem(
        sys.modules,
        "speech_recognition",
        SimpleNamespace(
            Recognizer=Recognizer,
            AudioData=lambda *args: args,
            UnknownValueError=ValueError,
        ),
    )
    service = GoogleSTTService(language="vi")
    frames = [f async for f in service.run_stt(b"\0\0" * 160)]
    assert len(frames) == 1 and isinstance(frames[0], TranscriptionFrame)
    assert frames[0].finalized and frames[0].text == "Kiểm tra trạng thái repo"
