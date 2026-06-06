import logging

from dotenv import load_dotenv
load_dotenv()  # Esporta i valori di .env in os.environ per le librerie terze (DeepSeek)

from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import bot.handlers as handlers
from bot.agents.summarizer import Summarizer
from bot.config import get_settings

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Unhandled exception in PTB dispatcher", exc_info=context.error)


async def post_init(application) -> None:
    """Inizializza i singleton dopo l'avvio dell'event loop."""
    handlers.summarizer = Summarizer()
    logger.info("VoxNote bot initialized.")


def main() -> None:
    settings = get_settings()

    app = (
        ApplicationBuilder()
        .token(settings.TELEGRAM_BOT_TOKEN.get_secret_value())
        .connect_timeout(10)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(10)
        .post_init(post_init)
        .build()
    )

    app.add_error_handler(error_handler)

    app.add_handler(CommandHandler("start", handlers.handle_start))

    # Audio in ogni forma: note vocali, file audio, documenti audio
    audio_filter = filters.VOICE | filters.AUDIO | filters.Document.AUDIO
    app.add_handler(MessageHandler(audio_filter, handlers.handle_audio))

    logger.info("Starting VoxNote bot (polling mode)...")
    app.run_polling()


if __name__ == "__main__":
    main()
