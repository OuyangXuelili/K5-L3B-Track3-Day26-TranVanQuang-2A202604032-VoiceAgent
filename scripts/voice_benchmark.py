"""Exercise the real WebRTC pipeline with reproducible Vietnamese speech input.

Synthetic speech is test input, never a claim of a human microphone recording.
Runtime audio, full transcripts and results stay in the ignored logs directory.
"""

from __future__ import annotations

import argparse
import asyncio
import fractions
import hashlib
import json
import time
from pathlib import Path

import av
import edge_tts
import httpx
import numpy as np
from aiortc import AudioStreamTrack, RTCConfiguration, RTCPeerConnection, RTCSessionDescription

ROOT = Path(__file__).resolve().parents[1]


async def question_audio(text: str, provider: str = "edge") -> np.ndarray:
    cache = ROOT / "logs" / "speech-input"
    cache.mkdir(parents=True, exist_ok=True)
    prefix = "" if provider == "edge" else "gtts-"
    path = cache / (prefix + hashlib.sha256(text.encode()).hexdigest()[:16] + ".mp3")
    if not path.exists() or path.stat().st_size == 0:
        for attempt in range(3):
            try:
                if provider == "gtts":
                    from gtts import gTTS

                    await asyncio.to_thread(
                        lambda: gTTS(text, lang="vi", timeout=(5, 15)).save(str(path))
                    )
                else:
                    await edge_tts.Communicate(
                        text, "vi-VN-NamMinhNeural", receive_timeout=15, max_retries=0
                    ).save(str(path))
                break
            except Exception:
                path.unlink(missing_ok=True)
                if attempt == 2:
                    raise
                await asyncio.sleep(2)
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    with av.open(str(path)) as container:
        frames = [
            p.to_ndarray().flatten()
            for f in container.decode(audio=0)
            for p in resampler.resample(f)
        ]
    return np.concatenate(frames)


class SpeechTrack(AudioStreamTrack):
    def __init__(self):
        super().__init__()
        self.samples = np.zeros(0, dtype=np.int16)
        self.offset = 0
        self.pts = 0
        self.origin: float | None = None
        self.finished = asyncio.Event()
        self.finished.set()
        self.speech_end: float | None = None

    def speak(self, samples):
        self.samples = samples
        self.offset = 0
        self.speech_end = None
        self.finished.clear()

    async def recv(self):
        if self.origin is None:
            self.origin = time.monotonic()
        if time.monotonic() - (self.origin + self.pts / 16000) > 0.1:
            self.origin = time.monotonic() - self.pts / 16000
        await asyncio.sleep(max(0, self.origin + self.pts / 16000 - time.monotonic()))
        pcm = np.zeros(320, dtype=np.int16)
        remaining = len(self.samples) - self.offset
        if remaining > 0:
            count = min(320, remaining)
            pcm[:count] = self.samples[self.offset : self.offset + count]
            self.offset += count
            if self.offset >= len(self.samples):
                self.speech_end = time.monotonic()
                self.finished.set()
        frame = av.AudioFrame.from_ndarray(pcm.reshape(1, -1), format="s16", layout="mono")
        frame.sample_rate = 16000
        frame.pts = self.pts
        frame.time_base = fractions.Fraction(1, 16000)
        self.pts += 320
        return frame


async def run(args):
    cases = json.loads((ROOT / args.questions).read_text(encoding="utf-8"))[
        args.start : args.start + args.limit
    ]
    inputs = [
        await question_audio(c.get("spoken_question", c["question"]), args.input_provider)
        for c in cases
    ]
    pc = RTCPeerConnection(RTCConfiguration(iceServers=[]))
    microphone = SpeechTrack()
    pc.addTrack(microphone)
    channel = pc.createDataChannel("rtvi-ai")
    ready = asyncio.Event()
    last_audio = 0.0
    first_audio: float | None = None
    events = []

    @channel.on("open")
    def on_open():
        channel.send(
            json.dumps(
                {
                    "id": "benchmark",
                    "label": "rtvi-ai",
                    "type": "client-ready",
                    "data": {"version": "2.4.0"},
                }
            )
        )

    @channel.on("message")
    def on_message(message):
        if not isinstance(message, str):
            return
        try:
            event = json.loads(message)
        except ValueError:
            return
        events.append({"at": time.monotonic(), **event})
        if event.get("type") == "bot-ready":
            ready.set()

    @pc.on("track")
    async def on_track(track):
        nonlocal last_audio, first_audio
        if track.kind != "audio":
            return
        try:
            while True:
                frame = await track.recv()
                if np.max(np.abs(frame.to_ndarray().astype(np.float32))) > 200:
                    last_audio = time.monotonic()
                    if microphone.speech_end is not None and first_audio is None:
                        first_audio = last_audio
        except Exception:
            pass

    before = set((ROOT / "logs").glob("transcript-*.jsonl"))
    await pc.setLocalDescription(await pc.createOffer())
    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            args.url + "/api/offer",
            json={"sdp": pc.localDescription.sdp, "type": pc.localDescription.type},
        )
        response.raise_for_status()
        answer = response.json()
    await pc.setRemoteDescription(RTCSessionDescription(sdp=answer["sdp"], type=answer["type"]))
    await asyncio.wait_for(ready.wait(), 90)

    async def heartbeat():
        while channel.readyState == "open":
            channel.send("ping benchmark")
            await asyncio.sleep(2)

    heartbeat_task = asyncio.create_task(heartbeat())
    for _ in range(180):
        if any(e.get("type") == "bot-stopped-speaking" for e in events):
            break
        await asyncio.sleep(0.25)
    await asyncio.sleep(1)
    new_files = set((ROOT / "logs").glob("transcript-*.jsonl")) - before
    transcript = max(new_files, key=lambda p: p.stat().st_mtime)

    def records():
        return [json.loads(s) for s in transcript.read_text(encoding="utf-8").splitlines() if s]

    results = []
    try:
        for index, (case, samples) in enumerate(zip(cases, inputs, strict=True), 1):
            first_audio = None
            offset = len(records())
            print(f"VOICE {args.start + index}: {case['question']}", flush=True)
            microphone.speak(samples)
            try:
                await asyncio.wait_for(microphone.finished.wait(), len(samples) / 16000 + 15)
            except TimeoutError:
                results.append(
                    {
                        "index": index,
                        **case,
                        "records": records()[offset:],
                        "client_latency_s": None,
                        "error": "input_track_stopped",
                    }
                )
                break
            deadline = time.monotonic() + args.timeout
            new = []
            while time.monotonic() < deadline:
                await asyncio.sleep(0.3)
                new = records()[offset:]
                if pc.connectionState in {"failed", "closed"}:
                    break
                if any(r["role"] == "assistant" for r in new) and time.monotonic() - last_audio > 1:
                    break
            latency = (
                first_audio - microphone.speech_end
                if first_audio is not None and microphone.speech_end is not None
                else None
            )
            result = {
                "index": args.start + index,
                **case,
                "records": new,
                "client_latency_s": round(latency, 4) if latency is not None else None,
            }
            results.append(result)
            progress = ROOT / "logs" / args.output
            progress.mkdir(parents=True, exist_ok=True)
            (progress / "partial-results.json").write_text(
                json.dumps(
                    {"cases": results, "transcript": str(transcript.relative_to(ROOT))},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            print(json.dumps(result, ensure_ascii=False), flush=True)
            if pc.connectionState in {"failed", "closed"} or not any(
                r["role"] == "assistant" for r in new
            ):
                break
            await asyncio.sleep(1)
    finally:
        heartbeat_task.cancel()
        await pc.close()
        output = ROOT / "logs" / args.output
        output.mkdir(parents=True, exist_ok=True)
        (output / "results.json").write_text(
            json.dumps(
                {
                    "method": "Synthetic Vietnamese speech through actual WebRTC, STT, LLM, TTS",
                    "input_speech_provider": args.input_provider,
                    "transcript": str(transcript.relative_to(ROOT)),
                    "cases": results,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        (output / "rtvi.json").write_text(json.dumps(events, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:7860")
    parser.add_argument("--questions", default="eval/development.json")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--isolated", action="store_true")
    parser.add_argument("--output", default="benchmark-baseline")
    parser.add_argument("--timeout", type=float, default=90)
    parser.add_argument("--input-provider", choices=["edge", "gtts"], default="edge")
    arguments = parser.parse_args()
    if arguments.isolated:
        for index in range(arguments.start, arguments.start + arguments.limit):
            one = argparse.Namespace(**vars(arguments))
            one.start, one.limit = index, 1
            one.output = arguments.output + f"/case-{index + 1:02d}"
            asyncio.run(run(one))
    else:
        asyncio.run(run(arguments))
