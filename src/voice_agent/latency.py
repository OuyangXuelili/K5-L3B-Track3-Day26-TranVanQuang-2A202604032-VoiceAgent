"""Observe speech boundaries without adding timing delays to the pipeline."""

from __future__ import annotations

import math
import statistics

from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    TranscriptionFrame,
    UserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)
from pipecat.observers.base_observer import BaseObserver, FramePushed

from .transcript import TranscriptLogger


def summarize(values: list[float]) -> dict[str, float | int]:
    if not values:
        return {"count": 0, "mean_s": 0.0, "p90_s": 0.0}
    ordered = sorted(values)
    return {
        "count": len(values),
        "mean_s": round(statistics.mean(values), 4),
        "p90_s": round(ordered[max(0, math.ceil(0.9 * len(ordered)) - 1)], 4),
    }


class LatencyObserver(BaseObserver):
    """VAD-estimated speech end to first audio at the server's output transport.

    The VAD reports after its silence window, so subtract stop_secs to include that
    window in latency. This does not include browser jitter or speaker hardware.
    """

    def __init__(self, transcript: TranscriptLogger):
        super().__init__(observe_every_push=False)
        self.transcript = transcript
        self.speech_end: float | None = None
        self.bot_speaking = False
        self.last_user_start: float = -1.0

    async def on_push_frame(self, data: FramePushed):
        frame = data.frame
        now = data.timestamp / 1_000_000_000
        if isinstance(frame, TranscriptionFrame):
            self.transcript.write("stt", frame.text, finalized=frame.finalized)
        elif isinstance(frame, UserStartedSpeakingFrame):
            # A broadcast can produce both upstream and downstream copies.
            if now - self.last_user_start < 0.1:
                return
            self.last_user_start = now
            self.speech_end = None
            if self.bot_speaking:
                self.transcript.write("event", "Người dùng bắt đầu ngắt lời", event="barge_in")
        elif isinstance(frame, VADUserStoppedSpeakingFrame):
            self.speech_end = now - frame.stop_secs
        elif isinstance(frame, BotStartedSpeakingFrame):
            self.bot_speaking = True
            if self.speech_end is not None:
                elapsed = now - self.speech_end
                if elapsed >= 0:
                    self.transcript.write(
                        "metric",
                        "Bot bắt đầu phát âm thanh",
                        latency_s=round(elapsed, 4),
                        boundary="vad_estimated_end_to_transport_audio",
                    )
                self.speech_end = None
        elif isinstance(frame, BotStoppedSpeakingFrame):
            self.bot_speaking = False
