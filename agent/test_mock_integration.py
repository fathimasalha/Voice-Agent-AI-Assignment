import unittest
from unittest.mock import MagicMock, patch
from orchestrator import AgentOrchestrator
import json

class TestOrchestratorIntegration(unittest.TestCase):
    def setUp(self):
        self.orchestrator = AgentOrchestrator("fake-key", "http://localhost:3000")

    @patch('orchestrator.OpenAI')
    @patch('requests.get')
    def test_check_availability_tool_flow(self, mock_get, mock_openai_class):
        # 1. Setup Mock Client
        mock_client = mock_openai_class.return_value
        orchestrator = AgentOrchestrator("fake-key", "http://localhost:3000")
        
        # 1. Mock OpenAI Response with a Tool Call
        mock_completion = MagicMock()
        mock_choice = MagicMock()
        mock_message = MagicMock()
        
        # Simulate the LLM deciding to call 'check_availability'
        mock_tool_call = MagicMock()
        mock_tool_call.id = "call_123"
        mock_tool_call.function.name = "check_availability"
        mock_tool_call.function.arguments = json.dumps({"doctor_id": "d1", "date": "2024-03-10"})
        
        mock_message.tool_calls = [mock_tool_call]
        mock_message.content = None # Tool calls usually have null content
        mock_choice.message = mock_message
        mock_completion.choices = [mock_choice]
        
        # Second call to OpenAI (after tool execution)
        mock_second_completion = MagicMock()
        mock_second_choice = MagicMock()
        mock_second_choice.message.content = "Dr. Sharma is available at 10 AM and 11 AM."
        mock_second_completion.choices = [mock_second_choice]
        
        mock_client.chat.completions.create.side_effect = [mock_completion, mock_second_completion]

        # 2. Mock Backend API Response
        mock_response = MagicMock()
        mock_response.text = json.dumps({"availableSlots": ["10:00", "11:00"]})
        mock_get.return_value = mock_response

        # 3. Execute
        response = orchestrator.get_response("Is Dr. Sharma available?", "test_session")

        # 4. Verify Correctness
        # Check if backend was called correctly
        mock_get.assert_called_with("http://localhost:3000/api/doctors/d1/availability", params={"date": "2024-03-10"})
        # Check if final response matches expected mock output
        self.assertEqual(response, "Dr. Sharma is available at 10 AM and 11 AM.")
        print("\nVerification SUCCESS: Tool Orchestration -> Backend API flow is CORRECT.")

if __name__ == "__main__":
    unittest.main()
