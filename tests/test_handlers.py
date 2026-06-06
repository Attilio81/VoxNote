from unittest.mock import AsyncMock, MagicMock

import pytest

from bot import handlers
from bot.handlers import chunk_text


# ----------------------------- chunk_text -----------------------------

def test_chunk_text_short_stays_single():
    assert chunk_text("ciao") == ["ciao"]


def test_chunk_text_empty():
    assert chunk_text("") == [""]


def test_chunk_text_splits_on_limit():
    text = "\n".join(["riga"] * 50)  # righe corte, separate da newline
    chunks = chunk_text(text, size=20)
    assert all(len(c) <= 20 for c in chunks)
    # Ricostruendo si ottiene il testo originale (i confini sono le newline)
    assert "\n".join(chunks) == text


def test_chunk_text_splits_long_single_line():
    text = "a" * 100
    chunks = chunk_text(text, size=30)
    assert all(len(c) <= 30 for c in chunks)
    assert "".join(chunks) == text


# ----------------------------- handle_audio -----------------------------

@pytest.fixture
def authorized_settings(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "x")
    monkeypatch.setenv("AUTHORIZED_USER_ID", "42")
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "x")
    from bot.config import get_settings
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _make_update(user_id: int):
    update = MagicMock()
    update.effective_user.id = user_id
    update.message.voice.file_id = "file123"
    update.message.audio = None
    update.message.document = None

    processing_msg = MagicMock()
    processing_msg.delete = AsyncMock()
    update.message.reply_text = AsyncMock(return_value=processing_msg)
    return update, processing_msg


def _make_context():
    context = MagicMock()
    tg_file = MagicMock()
    tg_file.download_to_drive = AsyncMock()
    context.bot.get_file = AsyncMock(return_value=tg_file)
    return context


async def test_handle_audio_unauthorized_ignored(authorized_settings, monkeypatch):
    update, _ = _make_update(user_id=999)  # diverso da AUTHORIZED_USER_ID=42
    context = _make_context()
    monkeypatch.setattr(handlers, "transcribe", AsyncMock())

    await handlers.handle_audio(update, context)

    update.message.reply_text.assert_not_called()


async def test_handle_audio_sends_transcription_and_summary(authorized_settings, monkeypatch):
    update, processing_msg = _make_update(user_id=42)
    context = _make_context()

    monkeypatch.setattr(handlers, "transcribe", AsyncMock(return_value="testo trascritto"))
    fake_summarizer = MagicMock()
    fake_summarizer.summarize = AsyncMock(return_value="riassunto")
    monkeypatch.setattr(handlers, "summarizer", fake_summarizer)

    await handlers.handle_audio(update, context)

    processing_msg.delete.assert_awaited_once()
    sent = [c.args[0] for c in update.message.reply_text.call_args_list]
    # primo reply = messaggio di stato, poi trascrizione, poi riassunto
    assert any("Trascrizione" in s and "testo trascritto" in s for s in sent)
    assert any("Riassunto" in s and "riassunto" in s for s in sent)


async def test_handle_audio_failed_transcription(authorized_settings, monkeypatch):
    update, processing_msg = _make_update(user_id=42)
    context = _make_context()

    monkeypatch.setattr(handlers, "transcribe", AsyncMock(return_value=None))
    fake_summarizer = MagicMock()
    fake_summarizer.summarize = AsyncMock()
    monkeypatch.setattr(handlers, "summarizer", fake_summarizer)

    await handlers.handle_audio(update, context)

    fake_summarizer.summarize.assert_not_called()
    sent = [c.args[0] for c in update.message.reply_text.call_args_list]
    assert any("Impossibile trascrivere" in s for s in sent)


async def test_handle_audio_summary_failure_still_sends_transcription(authorized_settings, monkeypatch):
    update, processing_msg = _make_update(user_id=42)
    context = _make_context()

    monkeypatch.setattr(handlers, "transcribe", AsyncMock(return_value="testo"))
    fake_summarizer = MagicMock()
    fake_summarizer.summarize = AsyncMock(side_effect=RuntimeError("boom"))
    monkeypatch.setattr(handlers, "summarizer", fake_summarizer)

    await handlers.handle_audio(update, context)

    sent = [c.args[0] for c in update.message.reply_text.call_args_list]
    assert any("testo" in s for s in sent)
    assert any("Riassunto non disponibile" in s for s in sent)
