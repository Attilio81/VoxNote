import logging
import os
import tempfile

from telegram import Update
from telegram.ext import ContextTypes

from bot.agents.summarizer import Summarizer
from bot.agents.transcriber import transcribe
from bot.config import get_settings

logger = logging.getLogger(__name__)

# Singleton inizializzato in main.py via post_init()
summarizer: Summarizer = None  # type: ignore

_TELEGRAM_MAX_CHARS = 4096


def is_authorized(update: Update) -> bool:
    user = update.effective_user
    return user is not None and user.id == get_settings().AUTHORIZED_USER_ID


def chunk_text(text: str, size: int = _TELEGRAM_MAX_CHARS) -> list[str]:
    """Spezza il testo in blocchi entro il limite di Telegram.

    Spezza preferibilmente sui confini di riga; se una riga è più lunga del
    limite, la taglia in pezzi grezzi.
    """
    if not text:
        return [""]

    chunks: list[str] = []
    current = ""
    for line in text.split("\n"):
        while len(line) > size:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(line[:size])
            line = line[size:]
        candidate = line if not current else f"{current}\n{line}"
        if len(candidate) > size:
            chunks.append(current)
            current = line
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


async def _send_chunked(update: Update, text: str) -> None:
    """Invia il testo spezzandolo in più messaggi se supera il limite Telegram."""
    for chunk in chunk_text(text):
        await update.message.reply_text(chunk)


def _resolve_audio(update: Update):
    """Estrae (file_id, suffisso) dal messaggio, qualunque sia il tipo di audio.

    Gestisce note vocali native, file audio e documenti audio. Ritorna None se
    il messaggio non contiene audio.
    """
    msg = update.message
    if msg.voice:
        return msg.voice.file_id, ".ogg"
    if msg.audio:
        name = msg.audio.file_name or ""
        suffix = os.path.splitext(name)[1] or ".mp3"
        return msg.audio.file_id, suffix
    if msg.document:
        name = msg.document.file_name or ""
        suffix = os.path.splitext(name)[1] or ".ogg"
        return msg.document.file_id, suffix
    return None


async def handle_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update):
        return
    await update.message.reply_text(
        "🎙 *VoxNote attivo!*\n\n"
        "Inoltrami una nota vocale di WhatsApp (o un file audio) e ti rispondo con:\n"
        "1️⃣ la trascrizione completa\n"
        "2️⃣ un riassunto in italiano",
        parse_mode="Markdown",
    )


async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update):
        return

    resolved = _resolve_audio(update)
    if resolved is None:
        return
    file_id, suffix = resolved

    processing_msg = await update.message.reply_text("⏳ Trascrizione in corso...")

    tg_file = await context.bot.get_file(file_id)
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp_path = tmp.name
    try:
        await tg_file.download_to_drive(tmp_path)
        transcription = await transcribe(tmp_path)
    finally:
        os.unlink(tmp_path)

    if transcription is None:
        await processing_msg.delete()
        await update.message.reply_text(
            "⚠️ Impossibile trascrivere l'audio (file troppo grande o errore). Riprova."
        )
        return

    await processing_msg.delete()

    # Messaggio 1: trascrizione completa
    await _send_chunked(update, f"📝 Trascrizione:\n\n{transcription}")

    # Messaggio 2: riassunto in italiano
    try:
        summary = await summarizer.summarize(transcription)
        await _send_chunked(update, f"🧠 Riassunto:\n\n{summary}")
    except Exception as e:
        logger.error(f"Summary failed: {e}")
        await update.message.reply_text(
            "⚠️ Riassunto non disponibile (errore del motore). La trascrizione è qui sopra."
        )
