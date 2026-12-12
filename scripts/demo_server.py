"""Local browser UI and Pipecat PCM voice transport on port 7861."""

from __future__ import annotations

import argparse
import asyncio
import io
import wave
from pathlib import Path
from types import SimpleNamespace

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.responses import FileResponse
from pipecat.frames.frames import InputAudioRawFrame
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport
from voice_benchmark import question_audio

from voice_agent.bot import run_bot
from voice_agent.config import load_config
from voice_agent.pcm_serializer import BrowserPCMSerializer
from voice_agent.runtime_logging import configure_runtime_logging

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI()


@app.websocket("/ws")
async def voice_socket(websocket: WebSocket):
    await websocket.accept()
    cfg = load_config()
    cfg.validate()
    serializer = BrowserPCMSerializer()
    transport = FastAPIWebsocketTransport(
        websocket,
        FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            serializer=serializer,
            allowed_origins=[
                "http://127.0.0.1:7861",
                "http://localhost:7861",
                "http://127.0.0.1:7862",
                "http://localhost:7862",
            ],
        ),
    )

    async def test_audio(text, provider="gtts"):

        samples = await question_audio(text, provider=provider)
        for start in range(0, len(samples), 320):
            await transport.input().push_audio_frame(
                InputAudioRawFrame(
                    audio=samples[start : start + 320].tobytes(),
                    sample_rate=16000,
                    num_channels=1,
                )
            )
            await asyncio.sleep(0.02)
        await websocket.send_json({"type": "test-speech-ended"})
        for _ in range(100):
            await transport.input().push_audio_frame(
                InputAudioRawFrame(
                    audio=bytes(640),
                    sample_rate=16000,
                    num_channels=1,
                )
            )
            await asyncio.sleep(0.02)
        await websocket.send_json({"type": "test-input-ended"})

    serializer.test_audio_callback = test_audio
    try:
        await run_bot(transport, SimpleNamespace(handle_sigint=False), cfg)
    finally:
        tasks = list(serializer.test_tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


@app.get("/")
async def index():
    return FileResponse(Path(__file__).with_name("demo.html"))


@app.post("/api/offer")
async def offer(request: Request):
    async with httpx.AsyncClient(timeout=90) as client:
        result = await client.post("http://127.0.0.1:7860/api/offer", json=await request.json())
    return Response(result.content, status_code=result.status_code, media_type="application/json")


@app.get("/speech")
async def speech(text: str):
    if not 1 <= len(text) <= 250:
        raise HTTPException(400, "Câu hỏi phải có từ 1 đến 250 ký tự")
    samples = await question_audio(text, provider="gtts")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(samples.tobytes())
    return Response(buffer.getvalue(), media_type="audio/wav")


@app.post("/recording")
async def recording(request: Request):
    body = await request.body()
    if len(body) > 50_000_000:
        raise HTTPException(413, "Video vượt quá 50 MB")
    path = ROOT / "logs" / "voice-demo.webm"
    path.write_bytes(body)
    return {"saved": path.name, "bytes": len(body)}


@app.post("/events")
async def events(request: Request):
    body = await request.body()
    if len(body) > 1_000_000:
        raise HTTPException(413, "Nhật ký demo quá lớn")
    (ROOT / "logs" / "voice-demo-events.json").write_bytes(body)
    return {"saved": True}


if __name__ == "__main__":
    configure_runtime_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7861)
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)
