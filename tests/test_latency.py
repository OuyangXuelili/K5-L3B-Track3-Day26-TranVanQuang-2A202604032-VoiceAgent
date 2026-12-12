from types import SimpleNamespace

import pytest
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    UserStartedSpeakingFrame,
    VADUserStoppedSpeakingFrame,
)

from voice_agent.latency import LatencyObserver, summarize
from voice_agent.transcript import TranscriptLogger, read_transcript


async def test_observer_includes_vad_wait_and_ignores_greeting(tmp_path):
    log = TranscriptLogger("timing", log_dir=tmp_path)
    observer = LatencyObserver(log)

    async def push(frame, seconds):
        await observer.on_push_frame(SimpleNamespace(frame=frame, timestamp=int(seconds * 1e9)))

    await push(BotStartedSpeakingFrame(), 1)
    await push(BotStoppedSpeakingFrame(), 2)
    assert not log.path.exists()
    await push(VADUserStoppedSpeakingFrame(stop_secs=0.6), 5)
    await push(BotStartedSpeakingFrame(), 6.4)
    await push(BotStartedSpeakingFrame(), 6.5)
    rows = read_transcript(log.path)
    assert len(rows) == 1 and rows[0]["latency_s"] == pytest.approx(2.0)


async def test_resumed_user_turn_does_not_time_the_wrong_response(tmp_path):
    log = TranscriptLogger("resume", log_dir=tmp_path)
    observer = LatencyObserver(log)
    for frame, seconds in [
        (VADUserStoppedSpeakingFrame(stop_secs=0.2), 1),
        (UserStartedSpeakingFrame(), 1.1),
        (BotStartedSpeakingFrame(), 1.2),
    ]:
        await observer.on_push_frame(SimpleNamespace(frame=frame, timestamp=int(seconds * 1e9)))
    assert not log.path.exists()


def test_p90_uses_nearest_rank_and_empty_samples_are_explicit():
    assert summarize([])["count"] == 0
    assert summarize([1, 2, 3, 4, 20])["p90_s"] == 20
    assert summarize([1, 2, 3])["mean_s"] == 2
