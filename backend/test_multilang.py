import asyncio
import websockets
import json

async def test_language(text, language):
    uri = "ws://localhost:8000/ws/voice"
    async with websockets.connect(uri) as ws:
        payload = json.dumps({"text": text, "language": language})
        await ws.send(payload)
        response = await ws.recv()
        data = json.loads(response)
        print(f"\n=== {language.upper()} TEST ===")
        print(f"Input: {text}")
        print(f"Detected: {data.get('detected_language', '')}")
        print(f"Response: {data.get('content', '')}")
        print(f"Latency: {data.get('latency', '')}")

async def main():
    await test_language("मुझे डॉक्टर से मिलना है", "Hindi")
    await test_language("நாளை மருத்துவரை சந்திக்க வேண்டும்", "Tamil")

asyncio.run(main())
