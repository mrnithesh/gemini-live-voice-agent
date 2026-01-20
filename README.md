# Voice Agent

A simple real-time voice agent powered by Google's Gemini Live API.

## Prerequisites

- Python 3.11+
- A Google API key with access to the Gemini API

## Setup

1. **Get a Google API Key**

   Visit [Google AI Studio](https://aistudio.google.com/apikey) to create an API key.

2. **Set the API key as an environment variable**

   ```bash
   export GOOGLE_API_KEY="your_api_key_here"
   ```

3. **Activate the virtual environment**

   ```bash
   source venv/bin/activate
   ```

4. **Install dependencies** (if not already installed)

   ```bash
   uv pip install -r backend/requirements.txt
   ```

## Running the Voice Agent

Start the server:

```bash
cd /Users/nithesh.k/Documents/Code/voice-agent
source venv/bin/activate
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Then open your browser to: **http://localhost:8000**

## Usage

1. Click the orb or press **Space** to start speaking
2. Speak naturally - the AI will respond in real-time
3. Click again or press **Space** to stop

## Architecture

```
┌─────────────────┐     WebSocket     ┌─────────────────┐     WebSocket     ┌─────────────────┐
│                 │  ─────────────►   │                 │  ─────────────►   │                 │
│  Browser        │   Audio (PCM)     │  FastAPI        │   Audio (PCM)     │  Gemini Live    │
│  (HTML/JS)      │  ◄─────────────   │  Backend        │  ◄─────────────   │  API            │
│                 │   Audio (PCM)     │                 │   Audio (PCM)     │                 │
└─────────────────┘                   └─────────────────┘                   └─────────────────┘
```

## Technical Details

- **Input audio**: 16-bit PCM, 16kHz, mono
- **Output audio**: 16-bit PCM, 24kHz, mono
- **Model**: `gemini-2.5-flash-preview-native-audio-dialog`

## Troubleshooting

### "Microphone access denied"
- Make sure you're accessing the page via `localhost` (not `127.0.0.1`)
- Grant microphone permissions when prompted

### No audio response
- Check that your `GOOGLE_API_KEY` is set correctly
- Look at the terminal for error messages

### Echo/feedback
- Use headphones to prevent the AI from hearing its own responses
