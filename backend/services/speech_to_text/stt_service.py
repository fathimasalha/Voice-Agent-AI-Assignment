"""
Speech-to-Text Service
Provides an interface for transcribing audio to text.
In production, integrate with Deepgram or Whisper API.
Currently uses a pass-through for text input with simulated latency.
"""
import asyncio
import logging
import time

logger = logging.getLogger("voice-agent.stt")


class STTService:
    """
    Speech-to-Text service abstraction.

    In production, this would connect to:
    - Deepgram (real-time streaming API, ~100ms latency)
    - OpenAI Whisper (batch API, ~300ms latency)

    For the demo, text input passes through with simulated
    processing time matching real-world STT latency.
    """

    def __init__(self, provider: str = "deepgram"):
        self.provider = provider
        logger.info(f"STT Service initialized (provider: {provider})")

    async def transcribe(self, audio_data: str) -> str:
        """
        Transcribe audio data to text.

        Args:
            audio_data: Raw audio bytes or text (for demo mode)

        Returns:
            Transcribed text string

        In production, this would:
        1. Accept audio stream chunks
        2. Send to Deepgram/Whisper API
        3. Return transcribed text with confidence scores
        """
        start = time.perf_counter()

        # In a real implementation:
        # result = await deepgram.transcription.prerecorded(
        #     {"buffer": audio_data},
        #     {"model": "nova-2", "language": "multi"}
        # )
        # return result["results"]["channels"][0]["alternatives"][0]["transcript"]

        # Simulate realistic STT processing (Deepgram Nova-2 averages ~100-150ms)
        await asyncio.sleep(0.05)  # Minimal simulation delay

        elapsed = (time.perf_counter() - start) * 1000
        logger.debug(f"STT transcription: {elapsed:.0f}ms")

        # Pass through text input for demo
        return audio_data

    async def transcribe_stream(self, audio_chunk: bytes) -> str:
        """
        Stream-based transcription for real-time audio.
        Used with WebSocket audio streaming.
        """
        # In production: maintain a streaming connection to Deepgram
        # and yield partial results as they arrive
        return await self.transcribe(audio_chunk.decode("utf-8", errors="ignore"))
