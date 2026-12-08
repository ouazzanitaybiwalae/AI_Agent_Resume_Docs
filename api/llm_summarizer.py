# api/llm_summarizer.py
"""
Résumé abstractif par LLM (Groq / LLaMA 3.3), en « map-reduce » :

  1. le texte est découpé en parties (chunks) ;
  2. chaque partie est résumée en notes (idées, définitions, concepts clés) ;
  3. les notes sont fusionnées en un résumé final qui suit les consignes
     de l'utilisateur (hiérarchique, définitions, etc.).

Si la clé GROQ_API_KEY manque, ou si l'appel échoue, `try_llm_summary` renvoie
None et l'API retombe sur le résumé extractif existant.
"""
import os
import time
from typing import Callable, List, Optional

from dotenv import load_dotenv

# Charge api/.env même si le serveur est lancé depuis la racine du projet.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

from src.chunk_text import chunk_text_by_paragraphs

# llama-3.3-70b-versatile a été retiré par Groq le 16/08/2026 (remplaçant conseillé :
# openai/gpt-oss-120b). Le modèle se change sans toucher au code : SUMMARY_MODEL dans api/.env
MODEL = os.getenv("SUMMARY_MODEL", "openai/gpt-oss-120b")
MAX_RETRIES = 4
# Les modèles « reasoning » (gpt-oss) dépensent une partie du budget en raisonnement :
# on prévoit large, sinon la réponse peut sortir vide.
MAP_MAX_TOKENS = 2000
REDUCE_MAX_TOKENS = 4000
GROUP_SIZE = 6            # nombre de notes fusionnées par étape intermédiaire
MAX_NOTES_CHARS = 14000   # au-delà : fusion intermédiaire

SYSTEM_PROMPT = (
    "Tu es un assistant expert en résumé de documents. Tu es fidèle au texte : "
    "tu n'inventes jamais d'information absente. Tu réponds dans la langue du document."
)

MAP_PROMPT = """Voici la partie {i}/{n} d'un document de type « {doc_type} ».
Le texte vient d'un PDF : la ponctuation et la mise en page peuvent être perdues.

Extrais UNIQUEMENT ce qui se trouve dans cette partie :
- les idées principales (titres, grands axes) ;
- les définitions importantes, sous la forme « Terme : définition en une phrase » ;
- les concepts, outils ou méthodes clés ;
- les chiffres ou exemples essentiels.
Ne recopie pas de longs blocs de code ou de commandes : décris-les en une phrase.

Consignes de l'utilisateur : {instructions}

Réponds en notes courtes (puces). N'invente rien.

---
{chunk}
---"""

REDUCE_PROMPT = """Voici des notes extraites, dans l'ordre, d'un document de type « {doc_type} ».
Rédige le résumé final.

Consignes de l'utilisateur (prioritaires) : {instructions}

Si l'utilisateur ne précise pas de format, utilise cette structure :
## Grands axes
(plan hiérarchique : 1., 1.1, 1.2 ...)
## Définitions à retenir
- Terme : définition courte
## Concepts clés
- ...

Règles : reste fidèle aux notes, fusionne les doublons, sois concis, n'invente rien.

---
{notes}
---"""


def llm_enabled() -> bool:
    return bool(os.getenv("GROQ_API_KEY")) and os.getenv("USE_LLM_SUMMARY", "1") != "0"


def _get_client():
    from groq import Groq
    return Groq(api_key=os.getenv("GROQ_API_KEY"))


def _is_retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    if status in (429, 500, 502, 503, 504):
        return True
    return any(k in type(exc).__name__ for k in ("Timeout", "Connection", "RateLimit"))


def _chat(client, prompt: str, max_tokens: int) -> str:
    delay = 5
    for attempt in range(MAX_RETRIES):
        try:
            kwargs = dict(
                model=MODEL,
                max_completion_tokens=max_tokens,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
            )
            if MODEL.startswith("openai/gpt-oss"):
                kwargs["reasoning_effort"] = "low"
            resp = client.chat.completions.create(**kwargs)
            text = (resp.choices[0].message.content or "").strip()
            if not text:
                raise RuntimeError("réponse vide du modèle (budget de tokens épuisé ?)")
            return text
        except Exception as exc:
            if attempt == MAX_RETRIES - 1 or not _is_retryable(exc):
                raise
            print(f"[LLM] {type(exc).__name__} — nouvel essai dans {delay}s")
            time.sleep(delay)
            delay *= 2


def summarize_with_llm(
    text: str,
    doc_type: str = "general",
    instructions: str = "",
    client=None,
    chunker: Optional[Callable[[str], List[str]]] = None,
    verbose: bool = True,
) -> Optional[str]:
    client = client or _get_client()
    chunker = chunker or chunk_text_by_paragraphs
    instr = instructions.strip() or "aucune consigne particulière"
    chunks = [c for c in chunker(text) if c.strip()]
    if not chunks:
        return None

    # Petit document : un seul appel, directement sur le texte.
    if len(chunks) == 1:
        prompt = REDUCE_PROMPT.format(doc_type=doc_type, instructions=instr, notes=chunks[0])
        return _chat(client, prompt, REDUCE_MAX_TOKENS)

    # MAP : notes par partie
    notes: List[str] = []
    for i, chunk in enumerate(chunks, 1):
        if verbose:
            print(f"[LLM] Notes partie {i}/{len(chunks)}...")
        prompt = MAP_PROMPT.format(i=i, n=len(chunks), doc_type=doc_type,
                                   instructions=instr, chunk=chunk)
        notes.append(_chat(client, prompt, MAP_MAX_TOKENS))

    # Fusion intermédiaire si les notes sont trop longues pour une seule requête
    while sum(len(n) for n in notes) > MAX_NOTES_CHARS and len(notes) > GROUP_SIZE:
        grouped = []
        for k in range(0, len(notes), GROUP_SIZE):
            part = "\n\n".join(notes[k:k + GROUP_SIZE])
            prompt = REDUCE_PROMPT.format(doc_type=doc_type, instructions=instr, notes=part)
            grouped.append(_chat(client, prompt, MAP_MAX_TOKENS))
        notes = grouped

    # REDUCE : résumé final
    if verbose:
        print("[LLM] Fusion finale...")
    final_prompt = REDUCE_PROMPT.format(doc_type=doc_type, instructions=instr,
                                        notes="\n\n".join(notes))
    return _chat(client, final_prompt, REDUCE_MAX_TOKENS)


def try_llm_summary(text: str, doc_type: str = "general", instructions: str = "",
                    info: Optional[dict] = None) -> Optional[str]:
    """Résumé LLM, ou None (clé absente / échec) pour que l'appelant utilise l'extractif."""
    info = info if info is not None else {}
    if not llm_enabled():
        info["llm_status"] = "clé GROQ_API_KEY absente ou résumé IA désactivé"
        print("[LLM] Désactivé : GROQ_API_KEY absente (api/.env ?) ou USE_LLM_SUMMARY=0 "
              "— résumé extractif utilisé")
        return None
    print(f"[LLM] Résumé abstractif avec {MODEL}...")
    try:
        result = summarize_with_llm(text, doc_type, instructions)
        info["llm_status"] = "ok" if result else "réponse vide du modèle"
        return result or None
    except Exception as exc:
        info["llm_status"] = f"échec de l'appel ({type(exc).__name__})"
        print(f"[LLM] Échec ({type(exc).__name__}: {exc}) — repli sur le résumé extractif")
        return None
