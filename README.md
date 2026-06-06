# VoxNote 🎙

Bot Telegram che riceve un audio (es. una nota vocale di WhatsApp inoltrata in
chat), lo **trascrive** e ne genera un **riassunto in italiano**.

Risponde sempre con due messaggi:

1. 📝 la trascrizione completa
2. 🧠 il riassunto

Nessun database, nessuna archiviazione: riceve, risponde e dimentica.

## Come funziona

```
Audio WhatsApp ──inoltro──▶ Telegram ──▶ VoxNote
                                            │
                                  Whisper (trascrizione)
                                            │
                                  DeepSeek via Agno (riassunto)
                                            │
                              ◀── 2 messaggi: trascrizione + riassunto
```

Gestisce note vocali native di Telegram, file audio e documenti audio
(`.ogg`, `.opus`, `.mp3`, `.m4a`, …).

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # poi compila i valori
```

Variabili in `.env`:

| Variabile             | Descrizione                                  |
|-----------------------|----------------------------------------------|
| `TELEGRAM_BOT_TOKEN`  | Token del bot (da @BotFather)                |
| `AUTHORIZED_USER_ID`  | Il tuo user id Telegram (unico autorizzato)  |
| `OPENAI_API_KEY`      | Chiave OpenAI per la trascrizione (Whisper)  |
| `DEEPSEEK_API_KEY`    | Chiave DeepSeek per il riassunto             |

## Avvio

```bash
python -m bot.main          # oppure: ./run_bot.sh  /  start.bat (Windows)
```

## Test

```bash
pytest
```

## Struttura

```
bot/
├─ config.py            # settings (pydantic)
├─ main.py              # setup bot + polling
├─ handlers.py          # /start e gestione audio
└─ agents/
   ├─ transcriber.py    # Whisper
   └─ summarizer.py     # Agno + DeepSeek
```

## Limiti

- Audio max **25 MB** (limite Whisper). File più grandi vengono rifiutati.
- Trascrizioni lunghe oltre i 4096 caratteri vengono spezzate in più messaggi.
