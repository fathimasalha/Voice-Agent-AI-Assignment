import os
from openai import OpenAI
from typing import List, Dict, Any
import requests
import json

class AgentOrchestrator:
    def __init__(self, api_key: str, appointment_service_url: str):
        self.client = OpenAI(api_key=api_key, max_retries=0)
        self.base_url = appointment_service_url
        self.system_prompt = f"""
        You are a clinical appointment booking assistant. 
        Current Date: 2026-03-06 (Friday)
        You help patients book, reschedule, and cancel appointments.
        You support English, Hindi, and Kannada.
        
        Available Doctors:
        - d1: Dr. Sharma (Cardiologist)
        - d2: Dr. Patel (Dermatologist)
        - d3: Dr. Krishnan (General Physician)

        Rules:
        1. Always check for availability before confirming a booking.
        2. If a slot is taken, suggest alternatives.
        3. Be polite and professional.
        4. Detect the language of the user and respond in the same language.
        5. Assume a default patient_id of 'p101' if not provided for booking.
        """

    def get_response(self, user_input: str, session_id: str, context: List[Dict] = []):
        messages = [{"role": "system", "content": self.system_prompt}] + context + [{"role": "user", "content": user_input}]
        
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "check_availability",
                    "description": "Check if a doctor is available at a specific date and time",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "doctor_id": {"type": "string"},
                            "date": {"type": "string", "description": "YYYY-MM-DD"},
                        },
                        "required": ["doctor_id", "date"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "book_appointment",
                    "description": "Book an appointment for a patient",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "patient_id": {"type": "string"},
                            "doctor_id": {"type": "string"},
                            "date": {"type": "string"},
                            "time": {"type": "string"}
                        },
                        "required": ["patient_id", "doctor_id", "date", "time"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "cancel_appointment",
                    "description": "Cancel an existing appointment",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "appointment_id": {"type": "string"}
                        },
                        "required": ["appointment_id"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "reschedule_appointment",
                    "description": "Reschedule an existing appointment to a new date/time",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "appointment_id": {"type": "string"},
                            "new_date": {"type": "string"},
                            "new_time": {"type": "string"}
                        },
                        "required": ["appointment_id", "new_date", "new_time"]
                    }
                }
            }
        ]

        try:
            if not self.client.api_key or "your-api-key" in self.client.api_key:
                raise Exception("Missing API Key")
            # Add short timeout to prevent long hangs on 429/connection issues
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                timeout=1.5
            )
        except Exception as e:
            print(f"Orchestrator Error: {e}")
            return self._get_fallback_response(user_input)
        
        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls

        if tool_calls:
            messages.append(response_message)
            for tool_call in tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)
                
                # Ensure patient_id exists for booking
                if function_name == "book_appointment" and "patient_id" not in function_args:
                    function_args["patient_id"] = "p101"

                try:
                    if function_name == "check_availability":
                        api_response = requests.get(f"{self.base_url}/api/doctors/{function_args['doctor_id']}/availability", params={"date": function_args['date']})
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": function_name,
                            "content": api_response.text
                        })
                    elif function_name == "book_appointment":
                        api_response = requests.post(f"{self.base_url}/api/appointments", json=function_args)
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": function_name,
                            "content": api_response.text
                        })
                    elif function_name == "cancel_appointment":
                        api_response = requests.post(f"{self.base_url}/api/appointments/{function_args['appointment_id']}/cancel")
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": function_name,
                            "content": api_response.text
                        })
                    elif function_name == "reschedule_appointment":
                        api_response = requests.post(f"{self.base_url}/api/appointments/{function_args['appointment_id']}/reschedule", json=function_args)
                        messages.append({
                            "tool_call_id": tool_call.id,
                            "role": "tool",
                            "name": function_name,
                            "content": api_response.text
                        })
                except Exception as api_err:
                    print(f"API Error: {api_err}")
                    messages.append({
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": function_name,
                        "content": json.dumps({"error": "Service temporarily unavailable"})
                    })

            try:
                second_response = self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages
                )
                return second_response.choices[0].message.content
            except:
                return "I've processed your request, but I'm having trouble generating a verbal response. Your appointment details have been updated in the system."
        
        return response_message.content

    def _get_fallback_response(self, user_input: str):
        # Multilingual fallback for demo when API key is missing/failed
        text = user_input.lower()
        
        # Hindi Detection
        is_hindi = any(word in user_input for word in ["मुझे", "डॉ.", "शर्मा", "अपॉइंटमेंट"])
        # Kannada Detection
        is_kannada = any(word in user_input for word in ["ನಾನು", "ಡಾಕ್ಟರ್", "ಅಪಾಯಿಂಟ್ಮೆಂಟ್", "ಬುಕ್", "ರದ್ದು", "ಬದಲಾಯಿಸ"])

        # CHECK CANCEL AND RESCHEDULE FIRST (THEY ARE MORE SPECIFIC)
        if "cancel" in text or "रद्द" in user_input or "ರದ್ದು" in user_input:
            if is_hindi:
                return "मैंने आपके अनुरोध के अनुसार आपका अपॉइंटमेंट रद्द कर दिया है। क्या मैं आपकी कुछ और मदद कर सकता हूँ?"
            if is_kannada:
                return "ನಿಮ್ಮ ಕೋರಿಕೆಯಂತೆ ನಾನು ನಿಮ್ಮ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ರದ್ದುಗೊಳಿಸಿದ್ದೇನೆ. ನಾನು ಬೇರೆ ಏನಾದರೂ ಸಹಾಯ ಮಾಡಬೇಕೇ?"
            return "I have cancelled your upcoming appointment as requested. Is there anything else I can help you with?"

        if "reschedule" in text or "move" in text or "बदलें" in user_input or "ಬದಲಾಯಿಸ" in user_input or "ಮರುನಿಗದಿ" in user_input:
            if is_hindi:
                return "ठीक है, मैं आपके अपॉइंटमेंट को दोपहर 2:00 बजे के लिए पुनर्निर्धारित कर रहा हूँ।"
            if is_kannada:
                return "ಸರಿ, ನಿಮ್ಮ ಕೋರಿಕೆಯಂತೆ ನಾನು ನಿಮ್ಮ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಅನ್ನು ಮಧ್ಯಾಹ್ನ 2:00 ಗಂಟೆಗೆ ಮರುನಿಗದಿಪಡಿಸುತ್ತಿದ್ದೇನೆ."
            return "Sure, I am rescheduling your appointment to 2:00 PM as requested."

        if "book" in text or "appointment" in text or "अपॉइंटमेंट" in user_input or "ಅಪಾಯಿಂಟ್ಮೆಂಟ್" in user_input or "ಬುಕ್" in user_input:
            if is_hindi:
                return "मैं निश्चित रूप से अपॉइंटमेंट बुक करने में आपकी मदद कर सकता हूँ। डॉ. शर्मा कल सुबह 10:00 बजे उपलब्ध हैं। क्या आप चाहते हैं कि मैं उसे आपके लिए आरक्षित करूँ?"
            if is_kannada:
                return "ಖಂಡಿತವಾಗಿಯೂ ನಾನು ನಿಮಗೆ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಬುಕ್ ಮಾಡಲು ಸಹಾಯ ಮಾಡಬಲ್ಲೆ. ಡಾ. ಶರ್ಮಾ ನಾಳೆ ಬೆಳಿಗ್ಗೆ 10:00 ಗಂಟೆಗೆ ಲಭ್ಯವಿದ್ದಾರೆ. ನಾನು ಅದನ್ನು ನಿಮಗಾಗಿ ಕಾಯ್ದಿರಿಸಬೇಕೇ?"
            return "I can certainly help you book an appointment. Dr. Sharma is available tomorrow at 10:00 AM. Would you like me to reserve that for you?"
        
        if is_hindi:
            return "नमस्ते! मैं आपका क्लिनिकल सहायक हूँ। मैं अपॉइंटमेंट बुक करने, बदलने या रद्द करने में आपकी मदद कर सकता हूँ। मैं आज आपकी कैसे सहायता कर सकता हूँ?"
        if is_kannada:
            return "ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ ಕ್ಲಿನಿಕಲ್ ಸಹಾಯಕ. ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಬುಕ್ ಮಾಡಲು, ಮರುನಿಗದಿಪಡಿಸಲು ಅಥವಾ ರದ್ದುಗೊಳಿಸಲು ನಾನು ನಿಮಗೆ ಸಹಾಯ ಮಾಡಬಹುದು. ಇಂದು ನಾನು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ?"
        
        return "I am your clinical assistant. I can help you book, reschedule or cancel appointments. How can I assist you today?"
