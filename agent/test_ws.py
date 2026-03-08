import asyncio
import websockets

async def test_agent():
    uri = "ws://localhost:8000/ws/voice"
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected to agent")
            await websocket.send("Hello, I want to book an appointment")
            print("Sent: Hello, I want to book an appointment")
            response = await websocket.recv()
            print(f"Received: {response}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_agent())
