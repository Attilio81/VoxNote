import logging
import os

from openai import AsyncOpenAI

from bot.config import get_settings

logger = logging.getLogger(__name__)

_MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB — limite OpenAI Whisper


async def transcribe(file_path: str) -> str | None:
    """Trascrive un audio usando OpenAI Whisper.

    Ritorna il testo della trascrizione, oppure None in caso di errore.
    """
    if os.path.getsize(file_path) > _MAX_FILE_SIZE:
        logger.warning(f"Audio file too large to transcribe: {file_path}")
        return None

    settings = get_settings()
    try:
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value())
        with open(file_path, "rb") as f:
            result = await client.audio.transcriptions.create(
                file=f,
                model="whisper-1",
            )
        return result.text
    except Exception as e:
        logger.error(f"Transcription failed for {file_path}: {e}")
        return None
