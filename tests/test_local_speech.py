from __future__ import annotations

import sys
from types import SimpleNamespace

import av
import numpy as np
import pytest
from pipecat.frames.frames import ErrorFrame, TTSAudioRawFrame

from voice_agent.config import ConfigError, load_config
from voice_agent.knowledge import KnowledgeBase, parse_markdown
from voice_agent.speech import EdgeTTSService, GoogleTTSService


def test_local_speech_only_requires_llm_key(base_env):
    cfg = load_config(
        {
            **base_env,
            "STT_PROVIDER": "whisper",
            "TTS_PROVIDER": "edge",
            "TTS_VOICE": "vi-VN-HoaiMyNeural",
            "STT_INITIAL_PROMPT": "Git, repo, commit",
        }
    )
    cfg.validate()
    assert cfg.stt_initial_prompt == "Git, repo, commit"
    assert cfg.model_for("stt") == "base"
    assert "edge" in cfg.summary()["tts"]


def test_aliases_help_retrieval_without_being_spoken():
    kb = KnowledgeBase(
        parse_markdown(
            "## Stage file\n> Từ khóa: Chọn từng tệp riêng lẻ\nChạy git add với đường dẫn file."
        )
    )
    hit = kb.search("chọn từng tệp riêng lẻ", min_score=0.5)[0]
    assert "Từ khóa" not in hit.entry.answer
    assert hit.entry.answer == "Chạy git add với đường dẫn file."


def mp3_bytes():
    encoder = av.CodecContext.create("libmp3lame", "w")
    encoder.sample_rate = 24000
    encoder.layout = "mono"
    encoder.format = "fltp"
    pcm = (np.sin(np.arange(4800) * (2 * np.pi * 440 / 24000)) * 0.2).astype(np.float32)
    frame = av.AudioFrame.from_ndarray(pcm.reshape(1, -1), format="fltp", layout="mono")
    frame.sample_rate = 24000
    return b"".join(bytes(packet) for packet in [*encoder.encode(frame), *encoder.encode()])


@pytest.mark.asyncio
async def test_edge_decodes_chunked_mp3_to_pcm(monkeypatch):
    audio = mp3_bytes()

    class Speech:
        def __init__(self, text, voice, rate, **kwargs):
            assert text == "Xin chào" and rate == "+10%"

        async def stream(self):
            for start in range(0, len(audio), 137):
                yield {"type": "audio", "data": audio[start : start + 137]}

    monkeypatch.setitem(sys.modules, "edge_tts", SimpleNamespace(Communicate=Speech))
    service = EdgeTTSService(voice="vi-VN-HoaiMyNeural", speed=1.1)
    service._sample_rate = 24000
    frames = [frame async for frame in service.run_tts("Xin chào", "test-context")]
    assert frames and all(isinstance(frame, TTSAudioRawFrame) for frame in frames)
    assert all(frame.sample_rate == 24000 and frame.num_channels == 1 for frame in frames)
    assert len(b"".join(frame.audio for frame in frames)) > 4000


@pytest.mark.asyncio
async def test_edge_errors_do_not_expose_upstream_details(monkeypatch):
    class Unavailable:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("secret-token-in-upstream-url")

    monkeypatch.setitem(sys.modules, "edge_tts", SimpleNamespace(Communicate=Unavailable))
    service = EdgeTTSService(voice="vi-VN-HoaiMyNeural")
    frames = [frame async for frame in service.run_tts("Xin chào", "test-context")]
    assert len(frames) == 1 and isinstance(frames[0], ErrorFrame)
    assert "secret-token" not in frames[0].error


@pytest.mark.asyncio
async def test_google_tts_decodes_audio_and_keeps_pcm_contract(monkeypatch):
    audio = mp3_bytes()

    class Speech:
        def __init__(self, text, lang, timeout):
            assert text == "Xin chào" and lang == "vi"

        def write_to_fp(self, buffer):
            buffer.write(audio)

    monkeypatch.setitem(sys.modules, "gtts", SimpleNamespace(gTTS=Speech))
    service = GoogleTTSService(language="vi")
    service._sample_rate = 24000
    frames = [frame async for frame in service.run_tts("Xin chào", "google-context")]
    assert frames and all(isinstance(frame, TTSAudioRawFrame) for frame in frames)
    assert all(frame.sample_rate == 24000 and frame.num_channels == 1 for frame in frames)


def test_google_tts_does_not_silently_ignore_speed(base_env):
    cfg = load_config({**base_env, "TTS_PROVIDER": "gtts", "TTS_SPEED": "1.2"})
    with pytest.raises(ConfigError, match="TTS_SPEED"):
        cfg.validate()
