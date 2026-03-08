"""
Real-Time Multilingual Voice AI Agent - Main Entry Point
FastAPI application with WebSocket voice pipeline and REST API
"""
import os
import sys
import time
import json
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Add parent dir to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from api.routes.appointments import router as appointments_router
from api.routes.doctors import router as doctors_router
from api.routes.campaigns import router as campaigns_router
from agent.reasoning.orchestrator import AgentOrchestrator
from services.speech_to_text.stt_service import STTService
from services.text_to_speech.tts_service import TTSService
from services.language_detection.detector import LanguageDetector
from memory.session_memory.redis_memory import SessionMemory
from memory.persistent_memory.patient_store import PatientStore

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'), override=True)

# ── Logging ──────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("voice-agent")

# ── Lifespan ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Voice AI Agent starting up...")
    yield
    logger.info("🛑 Voice AI Agent shutting down...")

# ── App ──────────────────────────────────────────────────
app = FastAPI(
    title="Voice AI Agent",
    description="Real-Time Multilingual Voice AI Agent for Clinical Appointment Booking",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Mount REST routes ────────────────────────────────────
app.include_router(appointments_router, prefix="/api")
app.include_router(doctors_router, prefix="/api")
app.include_router(campaigns_router, prefix="/api")

# ── Service singletons ───────────────────────────────────
APPOINTMENT_SERVICE_URL = os.getenv("APPOINTMENT_SERVICE_URL", "http://localhost:3000")

orchestrator = AgentOrchestrator(
    api_key=os.getenv("OPENAI_API_KEY", ""),
    appointment_service_url=APPOINTMENT_SERVICE_URL,
)
stt_service = STTService()
tts_service = TTSService()
lang_detector = LanguageDetector()
session_memory = SessionMemory()
patient_store = PatientStore()


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "voice-ai-agent", "timestamp": time.time()}


# ── WebSocket Voice Pipeline ─────────────────────────────
@app.websocket("/ws/voice")
async def voice_endpoint(websocket: WebSocket):
    await websocket.accept()
    session_id = f"sess_{id(websocket)}_{int(time.time())}"
    context: list[dict] = []

    logger.info(f"[{session_id}] WebSocket connected")

    try:
        while True:
            try:
                pipeline_start = time.perf_counter()

                # Receive raw data (text or JSON with language)
                data = await websocket.receive_text()

                # Parse incoming data — support JSON { text, language } or raw text
                frontend_language = None
                try:
                    parsed = json.loads(data)
                    if isinstance(parsed, dict) and "text" in parsed:
                        raw_text = parsed["text"]
                        frontend_language = parsed.get("language")
                    else:
                        raw_text = data
                except (json.JSONDecodeError, TypeError):
                    raw_text = data

                # ─── Stage 1: Speech-to-Text ───
                stt_start = time.perf_counter()
                user_text = await stt_service.transcribe(raw_text)
                stt_ms = (time.perf_counter() - stt_start) * 1000

                # ─── Stage 2: Language Detection ───
                lang_start = time.perf_counter()
                detected_lang = frontend_language if frontend_language in ("English", "Hindi", "Tamil") else lang_detector.detect(user_text)
                lang_ms = (time.perf_counter() - lang_start) * 1000

                # Persist language preference
                patient_id = session_memory.get_field(session_id, "patient_id") or "p101"
                patient_store.update_language(patient_id, detected_lang)

                # ─── Stage 3: LLM Agent Reasoning + Tool Calling ───
                llm_start = time.perf_counter()
                response_text = orchestrator.get_response(
                    user_input=user_text,
                    session_id=session_id,
                    context=context,
                    detected_language=detected_lang,
                )
                llm_ms = (time.perf_counter() - llm_start) * 1000

                # ─── Stage 4: Text-to-Speech ───
                tts_start = time.perf_counter()
                audio_ref = await tts_service.synthesize(response_text, detected_lang)
                tts_ms = (time.perf_counter() - tts_start) * 1000

                # ─── Total Latency ───
                total_ms = (time.perf_counter() - pipeline_start) * 1000

                # Update conversation context
                context.append({"role": "user", "content": user_text})
                context.append({"role": "assistant", "content": response_text})

                # Store in session memory
                session_memory.update(session_id, {
                    "last_intent": orchestrator.last_intent,
                    "detected_language": detected_lang,
                    "context_length": len(context),
                })

                # Log latency breakdown
                latency_breakdown = {
                    "stt": f"{stt_ms:.0f}ms",
                    "language_detection": f"{lang_ms:.0f}ms",
                    "reasoning": f"{llm_ms:.0f}ms",
                    "tts": f"{tts_ms:.0f}ms",
                    "total": f"{total_ms:.0f}ms",
                }
                logger.info(
                    f"[{session_id}] Latency ─ STT:{stt_ms:.0f}ms │ "
                    f"Lang:{lang_ms:.0f}ms │ LLM:{llm_ms:.0f}ms │ "
                    f"TTS:{tts_ms:.0f}ms │ Total:{total_ms:.0f}ms"
                )

                # Send response
                await websocket.send_text(json.dumps({
                    "role": "agent",
                    "content": response_text,
                    "detected_language": detected_lang,
                    "latency": f"{total_ms:.0f}ms",
                    "breakdown": latency_breakdown,
                }))

            except WebSocketDisconnect:
                raise
            except Exception as e:
                logger.error(f"[{session_id}] Pipeline error: {e}", exc_info=True)
                await websocket.send_text(json.dumps({
                    "role": "agent",
                    "content": "I apologize, but I encountered a technical error. Please try again.",
                    "latency": "0ms",
                    "breakdown": {},
                }))

    except WebSocketDisconnect:
        logger.info(f"[{session_id}] WebSocket disconnected")
    finally:
        session_memory.cleanup(session_id)


# ── Entry point ──────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
