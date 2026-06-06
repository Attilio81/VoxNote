import logging

from agno.agent import Agent
from agno.models.deepseek import DeepSeek

logger = logging.getLogger(__name__)

INSTRUCTIONS = """Sei un assistente che riassume trascrizioni di messaggi vocali.

Ricevi il testo trascritto di una nota vocale e produci un riassunto.

Regole:
- Scrivi SEMPRE in italiano, qualunque sia la lingua del testo originale.
- Riassunto conciso: 2-4 frasi di prosa scorrevole che catturino i punti chiave,
  le richieste e le eventuali azioni da compiere.
- Se il messaggio contiene domande o richieste esplicite, mettile in evidenza.
- Niente preamboli tipo "Ecco il riassunto": vai dritto al contenuto.
- Se il testo è molto breve, riassumi comunque in una frase."""


class Summarizer:
    def __init__(self) -> None:
        self._agent = Agent(
            model=DeepSeek(id="deepseek-v4-flash"),
            instructions=INSTRUCTIONS,
        )

    async def summarize(self, text: str) -> str:
        """Riassume in italiano il testo trascritto.

        Ritorna il riassunto come stringa. Solleva eccezione in caso di errore,
        gestito a monte dal chiamante.
        """
        response = await self._agent.arun(text)
        content = response.content
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"Summarizer returned unexpected output: {content!r}")
        return content.strip()
