"""
Voice Agent Backend - FastAPI WebSocket server that proxies audio to Google's Gemini Live API.
"""

import asyncio
import base64
import json
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from google import genai

load_dotenv()

# Gemini Live API configuration
MODEL = "gemini-2.5-flash-native-audio-preview-12-2025"
CONFIG = {
    "response_modalities": ["AUDIO"],
    "system_instruction": "You are a Nilaa, a helpful and friendly AI voice assistant. Keep your responses concise and conversational. You are going to reply to the users in the mix of Languages English and Tamil. ",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("WARNING: GOOGLE_API_KEY not set. The voice agent will not work.")
    else:
        print("Google API key loaded successfully.")
    yield


app = FastAPI(title="Voice Agent", lifespan=lifespan)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for voice communication."""
    print(f"WebSocket connection attempt from {websocket.client}")
    await websocket.accept()
    print("Client connected successfully")

    receive_task = None
    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

    try:
        # Connect to Gemini using async context manager
        async with client.aio.live.connect(model=MODEL, config=CONFIG) as session:
            print("Connected to Gemini Live API")
            
            # Notify client that Gemini is connected
            await websocket.send_json({"type": "ready"})

            # Flag to control the receive loop
            is_running = True

            async def receive_responses():
                """Receive and forward audio responses from Gemini to the client."""
                nonlocal is_running
                try:
                    while is_running:
                        turn = session.receive()
                        async for response in turn:
                            if not is_running:
                                break
                            if response.server_content and response.server_content.model_turn:
                                for part in response.server_content.model_turn.parts:
                                    if part.inline_data and isinstance(
                                        part.inline_data.data, bytes
                                    ):
                                        # Send audio back to browser as base64
                                        audio_b64 = base64.b64encode(
                                            part.inline_data.data
                                        ).decode("utf-8")
                                        await websocket.send_json(
                                            {"type": "audio", "data": audio_b64}
                                        )

                            # Handle interruption
                            if (
                                response.server_content
                                and response.server_content.interrupted
                            ):
                                await websocket.send_json({"type": "interrupted"})
                            
                            # Handle turn complete
                            if (
                                response.server_content
                                and response.server_content.turn_complete
                            ):
                                await websocket.send_json({"type": "turn_complete"})

                except asyncio.CancelledError:
                    pass
                except Exception as e:
                    print(f"Error receiving from Gemini: {e}")
                    if is_running:
                        try:
                            await websocket.send_json({"type": "error", "message": str(e)})
                        except Exception:
                            pass

            # Start receiving responses in background
            receive_task = asyncio.create_task(receive_responses())

            # Handle incoming audio from browser
            while True:
                try:
                    data = await websocket.receive_text()
                    message = json.loads(data)

                    if message.get("type") == "audio":
                        # Decode base64 audio and send to Gemini
                        audio_bytes = base64.b64decode(message["data"])
                        await session.send_realtime_input(
                            audio={"data": audio_bytes, "mime_type": "audio/pcm"}
                        )

                except WebSocketDisconnect:
                    print("Client disconnected")
                    is_running = False
                    break

    except Exception as e:
        print(f"WebSocket/Gemini error: {e}")
        import traceback
        traceback.print_exc()
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass

    finally:
        print("Cleaning up session...")
        if receive_task:
            receive_task.cancel()
            try:
                await receive_task
            except asyncio.CancelledError:
                pass
        print("Session cleanup complete")


# Serve frontend static files
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
print(f"Frontend path: {frontend_path}")
print(f"Frontend exists: {os.path.exists(frontend_path)}")

if os.path.exists(frontend_path):
    @app.get("/")
    async def serve_frontend():
        return FileResponse(os.path.join(frontend_path, "index.html"))
    
    # Mount static files AFTER defining routes
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
