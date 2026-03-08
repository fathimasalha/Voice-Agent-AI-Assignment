import sys
import os
sys.path.append(os.path.join(os.getcwd(), 'agent'))
from orchestrator import AgentOrchestrator
from dotenv import load_dotenv

load_dotenv('agent/.env')

orchestrator = AgentOrchestrator(
    api_key=os.getenv("OPENAI_API_KEY"),
    appointment_service_url="http://localhost:3000"
)

print(f"API Key: {os.getenv('OPENAI_API_KEY')[:10]}...")
try:
    response = orchestrator.get_response("I want to book an appointment", "debug_session")
    print(f"Response: {response}")
except Exception as e:
    print(f"Exception: {e}")
