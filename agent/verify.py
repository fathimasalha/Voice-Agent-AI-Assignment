import time
import asyncio
import json
from orchestrator import AgentOrchestrator
import os
from dotenv import load_dotenv

load_dotenv()

def measure_latency(func, *args, **kwargs):
    start = time.time()
    result = func(*args, **kwargs)
    end = time.time()
    return result, (end - start) * 1000

def run_tests():
    # Load environment variables
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Skipping LLM tests: No API key provided.")
        return

    orchestrator = AgentOrchestrator(api_key, "http://localhost:3000")
    
    scenarios = [
        {"input": "Book cardiologist for tomorrow at 10 AM", "lang": "English"},
        {"input": "मुझे कल 11 बजे डॉक्टर शर्मा से मिलना है", "lang": "Hindi"},
        {"input": "நாளை மதியம் 2 மணிக்கு தோல் மருத்துவரை சந்திக்க வேண்டும்", "lang": "Tamil"}
    ]

    print(f"{'Language':<10} | {'Input':<40} | {'Latency (ms)':<15}")
    print("-" * 70)

    for s in scenarios:
        response, latency = measure_latency(orchestrator.get_response, s["input"], "test_sess")
        print(f"{s['lang']:<10} | {s['input']:<40} | {latency:<15.2f}")
        # print(f"Agent Response: {response[:50]}...")

if __name__ == "__main__":
    run_tests()
