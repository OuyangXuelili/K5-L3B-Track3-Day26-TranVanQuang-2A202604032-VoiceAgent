"""Send real speech audio to the Pipecat WebSocket PCM browser transport."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from urllib.parse import urlparse

import numpy as np
import websockets
from voice_benchmark import ROOT, question_audio


async def main(args):
    cases = json.loads((ROOT / args.questions).read_text(encoding="utf-8"))[
        args.start : args.start + args.limit
    ]
    inputs = [
        await question_audio(c.get("spoken_question", c["question"]), args.input_provider)
        for c in cases
    ]
    before = set((ROOT / "logs").glob("transcript-*.jsonl"))
    ready = asyncio.Event()
    stopped = asyncio.Event()
    microphone = np.zeros(0, dtype=np.int16)
    cursor = 0
    input_done = asyncio.Event()
    input_done.set()
    last_audio = 0.0
    first_audio = None
    speech_end = None
    events = []
    output = ROOT / "logs" / args.output
    output.mkdir(parents=True, exist_ok=True)
    results = []
    address = urlparse(args.url)
    for attempt in range(60):
        try:
            _, writer = await asyncio.open_connection(address.hostname, address.port or 80)
            writer.close()
            await writer.wait_closed()
            break
        except OSError:
            if attempt == 59:
                raise
            await asyncio.sleep(1)
    async with websockets.connect(
        args.url, max_size=2_000_000, origin="http://127.0.0.1:7861"
    ) as ws:

        async def send():
            nonlocal cursor, speech_end
            deadline = time.monotonic()
            while True:
                if args.server_input:
                    await asyncio.sleep(0.1)
                    continue
                pcm = np.zeros(320, dtype=np.int16)
                count = min(320, len(microphone) - cursor)
                if count > 0:
                    pcm[:count] = microphone[cursor : cursor + count]
                    cursor += count
                    if cursor >= len(microphone):
                        speech_end = time.monotonic()
                        input_done.set()
                await ws.send(pcm.tobytes())
                deadline = max(deadline + 0.02, time.monotonic())
                await asyncio.sleep(max(0, deadline - time.monotonic()))

        async def receive():
            nonlocal last_audio, first_audio, speech_end
            async for message in ws:
                if isinstance(message, bytes):
                    if (
                        np.max(np.abs(np.frombuffer(message, dtype=np.int16).astype(np.int32)))
                        > 200
                    ):
                        last_audio = time.monotonic()
                        if speech_end is not None and first_audio is None:
                            first_audio = last_audio
                else:
                    event = json.loads(message)
                    events.append(event)
                    if event.get("type") == "bot-ready":
                        ready.set()
                    if event.get("type") == "bot-stopped-speaking":
                        stopped.set()
                    if event.get("type") == "test-speech-ended":
                        speech_end = time.monotonic()
                        input_done.set()

        sender, receiver = asyncio.create_task(send()), asyncio.create_task(receive())
        await ws.send(
            json.dumps(
                {
                    "id": "pcm-benchmark",
                    "label": "rtvi-ai",
                    "type": "client-ready",
                    "data": {"version": "2.4.0"},
                }
            )
        )
        try:
            await asyncio.wait_for(ready.wait(), 180)
            await asyncio.wait_for(stopped.wait(), 90)
            await asyncio.sleep(1)
            transcript = max(
                set((ROOT / "logs").glob("transcript-*.jsonl")) - before,
                key=lambda p: p.stat().st_mtime,
            )

            def records():
                return [
                    json.loads(line) for line in transcript.read_text(encoding="utf-8").splitlines()
                ]

            for index, (case, audio) in enumerate(zip(cases, inputs, strict=True), 1):
                offset = len(records())
                first_audio = speech_end = None
                microphone, cursor = audio, 0
                stopped.clear()
                input_done.clear()
                if args.server_input:
                    await ws.send(
                        json.dumps(
                            {
                                "type": "test-audio",
                                "text": case.get("spoken_question", case["question"]),
                                "provider": args.input_provider,
                            }
                        )
                    )
                print(f"PCM {args.start + index}: {case['question']}", flush=True)
                await asyncio.wait_for(input_done.wait(), len(audio) / 16000 + 120)
                deadline = time.monotonic() + args.timeout
                while time.monotonic() < deadline:
                    new = records()[offset:]
                    if (
                        any(r["role"] == "assistant" for r in new)
                        and time.monotonic() - last_audio > 1
                    ):
                        break
                    await asyncio.sleep(0.2)
                new = records()[offset:]
                latency = first_audio - speech_end if first_audio and speech_end else None
                result = {
                    "index": args.start + index,
                    **case,
                    "records": new,
                    "client_latency_s": round(latency, 4) if latency is not None else None,
                }
                results.append(result)
                (output / "results.json").write_text(
                    json.dumps(
                        {
                            "transport": "WebSocket PCM",
                            "stimulus": "server PCM replay"
                            if args.server_input
                            else "client PCM replay",
                            "input_provider": args.input_provider,
                            "transcript": str(transcript.relative_to(ROOT)),
                            "cases": results,
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                print(json.dumps(result, ensure_ascii=False), flush=True)
                if not any(r["role"] == "assistant" for r in new):
                    break
                await asyncio.sleep(1)
        finally:
            sender.cancel()
            receiver.cancel()
            await asyncio.gather(sender, receiver, return_exceptions=True)
            (output / "events.json").write_text(
                json.dumps(events, ensure_ascii=False), encoding="utf-8"
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="ws://127.0.0.1:7861/ws")
    parser.add_argument("--questions", default="eval/development.json")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--isolated", action="store_true")
    parser.add_argument("--server-input", action="store_true")
    parser.add_argument("--input-provider", default="edge", choices=["edge", "gtts"])
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--output", default="pcm-development")
    arguments = parser.parse_args()
    if arguments.isolated:
        for index in range(arguments.start, arguments.start + arguments.limit):
            one = argparse.Namespace(**vars(arguments))
            one.start, one.limit = index, 1
            one.output = arguments.output + f"/case-{index + 1:02d}"
            try:
                asyncio.run(main(one))
            except Exception as exc:
                output = ROOT / "logs" / one.output
                output.mkdir(parents=True, exist_ok=True)
                (output / "failure.json").write_text(
                    json.dumps(
                        {"index": index + 1, "error": type(exc).__name__}, ensure_ascii=False
                    ),
                    encoding="utf-8",
                )
                print(f"PCM {index + 1} failed: {type(exc).__name__}", flush=True)
    else:
        asyncio.run(main(arguments))
