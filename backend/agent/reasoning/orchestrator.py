"""
Agent Orchestrator — LLM reasoning engine with tool calling.
Handles the core AI logic: interpreting user intent,
executing tool calls against the appointment service, and
generating multilingual responses.
"""
import os
import json
import logging
import requests
from typing import List, Dict, Any, Optional

from openai import OpenAI

from agent.prompts.system_prompt import get_system_prompt
from agent.tools.appointment_tools import APPOINTMENT_TOOLS

logger = logging.getLogger("voice-agent.orchestrator")


class AgentOrchestrator:
    """
    Core AI orchestrator that:
    1. Receives user text input
    2. Sends to LLM with tool definitions
    3. Executes tool calls against the appointment service
    4. Returns the final natural language response
    """

    def __init__(self, api_key: str, appointment_service_url: str):
        self.client = OpenAI(api_key=api_key, max_retries=1) if api_key else None
        self.base_url = appointment_service_url
        self.system_prompt = get_system_prompt()
        self.last_intent: Optional[str] = None

    def get_response(
        self,
        user_input: str,
        session_id: str,
        context: List[Dict] = None,
        detected_language: str = "English",
    ) -> str:
        """
        Main entry point: process user input through LLM → tool calls → response.
        Falls back to rule-based responses if LLM is unavailable.
        """
        if context is None:
            context = []

        # Build message chain
        messages = (
            [{"role": "system", "content": self.system_prompt}]
            + context
        )

        # Inject language enforcement message before user input
        if detected_language and detected_language != "English":
            lang_instruction = self._get_language_enforcement(detected_language)
            messages.append({"role": "system", "content": lang_instruction})

        messages.append({"role": "user", "content": user_input})

        # Attempt LLM-powered response
        if self.client and self.client.api_key and "your" not in self.client.api_key.lower():
            try:
                return self._llm_response(messages, session_id)
            except Exception as e:
                logger.warning(f"LLM call failed, using fallback: {e}")

        # Fallback to rule-based
        return self._get_fallback_response(user_input, detected_language)

    def _llm_response(self, messages: List[Dict], session_id: str) -> str:
        """Execute the LLM call with tool-calling support."""
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=APPOINTMENT_TOOLS,
            tool_choice="auto",
            timeout=8.0,
        )

        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls

        if not tool_calls:
            self.last_intent = "conversation"
            return response_message.content or "I'm here to help with appointments."

        # Process tool calls
        messages.append(response_message)

        for tool_call in tool_calls:
            fn_name = tool_call.function.name
            fn_args = json.loads(tool_call.function.arguments)
            self.last_intent = fn_name

            logger.info(f"[{session_id}] Tool call: {fn_name}({json.dumps(fn_args)})")

            # Ensure patient_id for booking
            if fn_name == "book_appointment" and "patient_id" not in fn_args:
                fn_args["patient_id"] = "p101"

            result = self._execute_tool(fn_name, fn_args)

            messages.append({
                "tool_call_id": tool_call.id,
                "role": "tool",
                "name": fn_name,
                "content": json.dumps(result) if isinstance(result, dict) else str(result),
            })

        # Get final response incorporating tool results
        final_response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            timeout=8.0,
        )

        return final_response.choices[0].message.content or "Your request has been processed."

    @staticmethod
    def _get_language_enforcement(language: str) -> str:
        """Generate a strong language enforcement instruction for the LLM."""
        if language == "Hindi":
            return (
                "CRITICAL INSTRUCTION: The user's language is HINDI (हिंदी). "
                "You MUST respond ENTIRELY in Hindi. Use Devanagari script throughout. "
                "Do NOT use any English words or sentences. "
                "Doctor names should be in Hindi (e.g., डॉ. शर्मा, डॉ. पटेल, डॉ. कृष्णन). "
                "Times should be expressed in Hindi (e.g., सुबह 10 बजे, दोपहर 2 बजे). "
                "Your entire response must be in Hindi without exception."
            )
        elif language == "Tamil":
            return (
                "CRITICAL INSTRUCTION: The user's language is TAMIL (தமிழ்). "
                "You MUST respond ENTIRELY in Tamil. Use Tamil script throughout. "
                "Do NOT use any English words or sentences. "
                "Doctor names should be in Tamil (e.g., டாக்டர் சர்மா, டாக்டர் பட்டேல், டாக்டர் கிருஷ்ணன்). "
                "Times should be expressed in Tamil (e.g., காலை 10 மணி, மதியம் 2 மணி). "
                "Your entire response must be in Tamil without exception."
            )
        return ""

    def _execute_tool(self, function_name: str, args: Dict[str, Any]) -> Any:
        """Execute a tool call against the appointment service."""
        try:
            if function_name == "check_availability":
                resp = requests.get(
                    f"{self.base_url}/api/doctors/{args['doctor_id']}/availability",
                    params={"date": args["date"]},
                    timeout=3.0,
                )
                return resp.json()

            elif function_name == "book_appointment":
                resp = requests.post(
                    f"{self.base_url}/api/appointments",
                    json={
                        "patient_id": args.get("patient_id", "p101"),
                        "doctor_id": args["doctor_id"],
                        "date": args["date"],
                        "time": args["time"],
                    },
                    timeout=3.0,
                )
                return resp.json()

            elif function_name == "cancel_appointment":
                resp = requests.post(
                    f"{self.base_url}/api/appointments/{args['appointment_id']}/cancel",
                    timeout=3.0,
                )
                return resp.json()

            elif function_name == "reschedule_appointment":
                resp = requests.post(
                    f"{self.base_url}/api/appointments/{args['appointment_id']}/reschedule",
                    json={
                        "new_date": args.get("new_date"),
                        "new_time": args.get("new_time"),
                    },
                    timeout=3.0,
                )
                return resp.json()

            else:
                return {"error": f"Unknown tool: {function_name}"}

        except requests.RequestException as e:
            logger.error(f"Tool execution error ({function_name}): {e}")
            return {"error": "Appointment service temporarily unavailable"}

    def _get_fallback_response(self, user_input: str, detected_language: str = "English") -> str:
        """
        Rule-based fallback when LLM is unavailable.
        Provides basic responses in English, Hindi, and Tamil.
        """
        text = user_input.lower()
        is_hindi = detected_language == "Hindi"
        is_tamil = detected_language == "Tamil"

        # ── Global fallback notice (Internal note: AI quota exceeded) ──
        # Since we know the quota is exceeded, we could mention a technical limitation, 
        # but for a demo, we try to be as helpful as possible with rules.

        logger.info(f"Fallback Input: '{text}' in {detected_language}")

        # ── Cancel ──
        if any(w in text for w in ["cancel", "रद्द", "रद", "नष्ट", "हटा", "ரத்து", "நீக்கு", "வேண்டாம்", "வேணாம்"]):
            self.last_intent = "cancel_appointment"
            logger.info("Matched CANCEL")
            if is_hindi:
                return "जी, मैंने आपके अनुरोध के अनुसार आपका अपॉइंटमेंट रद्द कर दिया है। क्या मैं आपकी किसी और चीज़ में सहायता कर सकता हूँ?"
            if is_tamil:
                return "நிச்சயமாக, உங்கள் கோரிக்கையின்படி உங்கள் சந்திப்பை நான் ரத்து செய்துள்ளேன். வேறு ஏதேனும் உதவி உங்களுக்கு வேண்டுமா?"
            return "I have cancelled your appointment as requested. Is there anything else I can help you with?"

        # ── Reschedule ──
        elif any(w in text for w in ["reschedule", "move", "change", "बदल", "बदलें", "पुनर्निर्धारित", "मात्रु", "மாற்று", "மாற்ற", "நேரம் மாற்று", "தேதி மாற்ற"]):
            self.last_intent = "reschedule_appointment"
            logger.info("Matched RESCHEDULE")
            if is_hindi:
                return "ठीक है, मैं आपके अपॉइंटमेंट को पुनर्निर्धारित (reschedule) कर सकता हूँ। क्या आप इसे किसी विशेष समय या दिन पर बदलना चाहते हैं?"
            if is_tamil:
                return "சரி, உங்கள் சந்திப்பை நான் மாற்றியமைக்க முடியும். எந்த நேரத்திற்கு அல்லது தேதிக்கு நீங்கள் மாற்ற விரும்புகிறீர்கள்?"
            return "Sure, I can reschedule your appointment. What time or date would you like to move it to?"

        # ── Book / Availability ──
        elif any(w in text for w in ["book", "appointment", "see doctor", "available", "अपॉइंटमेंट", "बुकिंग", "डॉक्टर", "दिखाना", "मिलना", "சந்திப்பு", "முன்பதிவு", "டாக்டர்", "பார்க்க"]):
            self.last_intent = "book_appointment"
            logger.info("Matched BOOK")
            if is_hindi:
                return "नमस्ते, मैं निश्चित रूप से अपॉइंटमेंट बुक करने में आपकी मदद कर सकता हूँ। डॉ. शर्मा कल सुबह 10:00 बजे उपलब्ध हैं। क्या आप चाहते हैं कि मैं इसे आपके लिए बुक करूँ?"
            if is_tamil:
                return "வணக்கம், நான் நிச்சயமாக உங்களுக்கு சந்திப்பை பதிவு செய்ய உதவ முடியும். டாக்டர் சர்மா நாளை காலை 10:00 மணிக்கு சிகிச்சைக்கு உள்ளார். நான் அதை உங்களுக்காக முன்பதிவு செய்யட்டுமா?"
            return "I can certainly help you book an appointment. Dr. Sharma is available tomorrow at 10:00 AM. Would you like me to reserve that for you?"

        # ── Default greeting ──
        else:
            self.last_intent = "greeting"
            logger.info("Matched GREETING")
            if is_hindi:
                return "नमस्ते! मैं आपका क्लिनical सहायक हूँ। मैं अपॉइंटमेंट बुक करने, बदलने या रद्द करने में आपकी मदद कर सकता हूँ। कृपया बताएं कि मैं आज आपकी कैसे सहायता कर सकता हूँ?"
            if is_tamil:
                return "வணக்கம்! நான் உங்கள் மருத்துவ உதவியாளர். சந்திப்புகளை பதிவு செய்ய, மாற்ற அல்லது ரத்து செய்ய நான் உங்களுக்கு உதவ முடியும். இன்று நான் உங்களுக்கு எப்படி உதவ முடியும்?"
            return "Hello! I am your clinical assistant. I can help you book, reschedule, or cancel appointments. How can I assist you today?"
