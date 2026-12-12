"""Local browser PCM protocol: binary audio and RTVI JSON messages."""

from __future__ import annotations

import asyncio
import json

from pipecat.frames.frames import (
    InputAudioRawFrame,
    InputTransportMessageFrame,
    OutputAudioRawFrame,
    OutputTransportMessageFrame,
    OutputTransportMessageUrgentFrame,
)
from pipecat.serializers.base_serializer import FrameSerializer


class BrowserPCMSerializer(FrameSerializer):
    def __init__(self):
        super().__init__(FrameSerializer.InputParams(ignore_rtvi_messages=False))
        self.test_audio_callback = None
        self.test_tasks = set()

    async def serialize(self, frame):
        if isinstance(frame, OutputAudioRawFrame):
            return frame.audio
        if isinstance(frame, (OutputTransportMessageFrame, OutputTransportMessageUrgentFrame)):
            return json.dumps(frame.message, ensure_ascii=False)
        return None

    async def deserialize(self, data):
        if isinstance(data, bytes):
            if len(data) % 2 or len(data) > 16000:
                return None
            return InputAudioRawFrame(audio=data, sample_rate=16000, num_channels=1)
        try:
            message = json.loads(data)
        except (ValueError, TypeError):
            return None
        if isinstance(message, dict):
            if message.get("type") == "test-audio" and self.test_audio_callback:
                text = str(message.get("text", ""))
                if 0 < len(text) <= 250:
                    provider = message.get("provider", "gtts")
                    if provider not in {"gtts", "edge"}:
                        return None
                    task = asyncio.create_task(self.test_audio_callback(text, provider))
                    self.test_tasks.add(task)
                    task.add_done_callback(self.test_tasks.discard)
                return None
            return InputTransportMessageFrame(message=message)
        return None
