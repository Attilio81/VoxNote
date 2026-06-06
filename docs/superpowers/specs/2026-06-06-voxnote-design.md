# VoxNote — Design

**Data:** 2026-06-06
**Stato:** approvato

## Obiettivo

Bot Telegram che riceve un audio (tipicamente una nota vocale di WhatsApp
inoltrata nella chat), lo trascrive e ne produce un riassunto. Risponde con
**due messaggi separati**:

1. La trascrizione completa del messaggio.
2. Un riassunto del contenuto, sempre in italiano.

Nessuna persistenza: il bot riceve, risponde e dimentica.

## Scelte di progetto

| Aspetto             | Decisione                                                       |
|---------------------|-----------------------------------------------------------------|
| Input audio         | Gestisce **tutti i tipi**: note vocali native, file audio, documenti audio |
| Motore trascrizione | OpenAI Whisper (`whisper-1`)                                    |
| Motore riassunto    | DeepSeek via Agno (`DeepSeek(id="deepseek-v4-flash")`)         |
| Lingua riassunto    | Sempre in italiano                                              |
| Persistenza         | Nessuna (nessun DB, nessun file)                               |
| Autorizzazione      | Solo un utente Telegram autorizzato (`AUTHORIZED_USER_ID`)     |

Il progetto ricalca le convenzioni del modulo `bot/` di BrainDrop (pydantic
settings, Agno, python-telegram-bot in polling), ma sfoltito: niente `db/`,
niente `admin/`, niente coordinator di enrichment.

## Architettura

```
VoxNote/
├─ .env.example
├─ .gitignore
├─ requirements.txt
├─ README.md
├─ start.bat
├─ run_bot.sh
└─ bot/
   ├─ __init__.py
   ├─ config.py            # pydantic settings
   ├─ main.py              # setup bot + registrazione handler (polling)
   ├─ handlers.py          # handle_start, handle_audio
   └─ agents/
      ├─ __init__.py
      ├─ transcriber.py    # Whisper
      └─ summarizer.py     # Agno Agent + DeepSeek
```

### Componenti

- **`config.py`** — `Settings(BaseSettings)` con i soli segreti necessari:
  `TELEGRAM_BOT_TOKEN`, `AUTHORIZED_USER_ID`, `OPENAI_API_KEY`,
  `DEEPSEEK_API_KEY`. `get_settings()` cache-ato con `lru_cache`.
  Cosa fa: carica e valida la configurazione. Dipende da: pydantic-settings, `.env`.

- **`transcriber.py`** — `async transcribe(file_path) -> str | None`. Riuso
  diretto di `bot/agents/voice.py` di BrainDrop: Whisper, limite 25 MB, ritorna
  `None` su errore. Cosa fa: audio → testo. Dipende da: openai.

- **`summarizer.py`** — classe `Summarizer` con `async summarize(text) -> str`.
  `Agent(model=DeepSeek(id="deepseek-v4-flash"), instructions=...)`. Istruzioni:
  riassunto conciso **in italiano**, prosa scorrevole. Output testuale semplice
  (nessuno schema strutturato). Cosa fa: testo → riassunto. Dipende da: agno, DeepSeek.

- **`handlers.py`** — `is_authorized()`, `handle_start()`, `handle_audio()`,
  più un helper `_send_chunked()` per spezzare messaggi oltre 4096 caratteri.
  Cosa fa: orchestra download → trascrizione → riassunto → due risposte.
  Dipende da: telegram, transcriber, summarizer, config.

- **`main.py`** — `ApplicationBuilder`, `post_init()` per istanziare il
  `Summarizer` singleton, registrazione handler, `run_polling()`.

## Flusso dati

1. L'utente inoltra l'audio WhatsApp nella chat col bot.
2. Un unico handler cattura `filters.VOICE | filters.AUDIO | filters.Document.AUDIO`.
3. Messaggio di stato: "⏳ Trascrizione in corso...".
4. Download del file su file temporaneo (suffisso dal mime/nome, default `.ogg`).
5. `transcribe()` → testo completo.
6. **Messaggio 1**: trascrizione completa (spezzata in più messaggi se > 4096 char).
7. `summarize()` → riassunto in italiano.
8. **Messaggio 2**: riassunto (prefisso "📝 *Riassunto:*").
9. Cancellazione del messaggio di stato; pulizia del file temporaneo.

## Gestione errori

| Caso                         | Comportamento                                                       |
|------------------------------|---------------------------------------------------------------------|
| File > 25 MB                 | Messaggio d'errore, ci si ferma (limite Whisper).                  |
| Trascrizione fallita (`None`)| Messaggio d'errore, niente riassunto.                              |
| Riassunto fallito            | Invio comunque la trascrizione + avviso "riassunto non disponibile".|
| Trascrizione > 4096 char     | Split in più messaggi consecutivi.                                 |
| Utente non autorizzato       | Messaggio ignorato (return silenzioso).                            |
| Eccezione non gestita        | `error_handler` globale logga, l'utente riceve un messaggio generico.|

## Testing

- `tests/test_handlers.py`: routing dell'handler audio e logica di split dei
  messaggi lunghi, con `transcribe`/`summarize` mockati (pytest + pytest-asyncio).
- Mock dei client esterni (Whisper, DeepSeek): nessuna chiamata di rete nei test.

## Dipendenze (`requirements.txt`)

```
python-telegram-bot>=21.0
agno
openai>=1.0.0
pydantic-settings>=2.0.0
python-dotenv
pytest
pytest-asyncio>=0.21
```

## Fuori scope (YAGNI)

- Database / archiviazione delle trascrizioni.
- Frontend / pannello admin.
- Enrichment, ricerca web, gestione URL/foto/YouTube.
- Riassunto multilingua (sempre italiano).
