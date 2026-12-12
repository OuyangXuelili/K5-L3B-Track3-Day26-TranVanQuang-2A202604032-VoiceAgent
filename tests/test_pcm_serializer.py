import json

import pytest
from pipecat.frames.frames import InputAudioRawFrame, OutputTransportMessageFrame, TTSAudioRawFrame

from voice_agent.pcm_serializer import BrowserPCMSerializer


@pytest.mark.asyncio
async def test_pcm_round_trip_has_declared_audio_format():
    serializer = BrowserPCMSerializer()
    audio = b"\1\0" * 320
    incoming = await serializer.deserialize(audio)
    assert isinstance(incoming, InputAudioRawFrame)
    assert incoming.audio == audio and incoming.sample_rate == 16000
    outgoing = TTSAudioRawFrame(audio=audio, sample_rate=24000, num_channels=1)
    assert await serializer.serialize(outgoing) == audio


@pytest.mark.asyncio
async def test_protocol_keeps_rtvi_json_and_rejects_malformed_audio():
    serializer = BrowserPCMSerializer()
    message = {"type": "bot-ready", "label": "rtvi-ai", "data": {"text": "Xin chào"}}
    encoded = await serializer.serialize(OutputTransportMessageFrame(message=message))
    assert json.loads(encoded) == message
    assert await serializer.deserialize(b"\0") is None
    assert await serializer.deserialize(bytes(16002)) is None
    assert await serializer.deserialize("invalid JSON") is None
