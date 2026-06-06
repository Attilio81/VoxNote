# VoxNote — Piano di implementazione

Spec: `docs/superpowers/specs/2026-06-06-voxnote-design.md`

## Task

1. **Scaffolding repo** — `.gitignore`, `.env.example`, `requirements.txt`,
   `pytest.ini`, `README.md`, script di avvio (`start.bat`, `run_bot.sh`).
2. **`bot/config.py`** — pydantic settings con i 4 segreti necessari.
3. **`bot/agents/transcriber.py`** — Whisper, riuso di `voice.py` di BrainDrop.
4. **`bot/agents/summarizer.py`** — Agno Agent + DeepSeek, riassunto in italiano.
5. **`bot/handlers.py`** — `is_authorized`, `handle_start`, `handle_audio`,
   helper `_send_chunked` per messaggi > 4096 char.
6. **`bot/main.py`** — setup bot, `post_init`, registrazione handler, polling.
7. **`tests/test_handlers.py`** — test split messaggi + routing con mock.
8. **Verifica** — `pytest` verde, commit.

## Note

- Whisper limite 25 MB già gestito in `transcribe`.
- Telegram limite messaggio 4096 char → `_send_chunked`.
- Nessuna chiamata di rete nei test (mock di `transcribe` e `Summarizer`).
