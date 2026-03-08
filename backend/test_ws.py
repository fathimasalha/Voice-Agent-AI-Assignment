import asyncio
import websockets
import json

async def test_ws():
    uri = "ws://localhost:8000/ws/voice"
    async with websockets.connect(uri) as websocket:
        await websocket.send("मुझे अपना अपॉइंटमेंट कल के लिए रीशेड्यूल करना है।")
        response = await websocket.recv()
        print("AGENT RESPONSE:", response)

asyncio.run(test_ws())
