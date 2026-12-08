import os
from typing import List, Optional
from dotenv import load_dotenv
from groq import Groq


load_dotenv()
# Client Anthropic
_client: Optional[Groq] = None


def get_client() -> Groq:
    """Create the Groq client on first use, not at import time."""
    global _client
    if _client is None:
        _client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    return _client


# llama-3.3-70b-versatile a été retiré par Groq (16/08/2026)
MODEL = os.getenv("SUMMARY_MODEL", "openai/gpt-oss-120b")

SYSTEM_PROMPT = """Tu es un assistant expert en résumé de documents.
Ton rôle est de produire des résumés fidèles, concis et structurés.
Tu ne dois jamais inventer d'informations absentes du texte source.
Réponds toujours dans la même langue que le document fourni."""


def build_summary_prompt(chunk: str, doc_type: str = "général", instructions: str = "") -> str:
    base_prompt = f"""Voici un extrait d'un document de type "{doc_type}".
Résume cet extrait en identifiant les idées clés, les faits importants et les points essentiels.
Sois concis mais exhaustif sur les éléments importants.
"""
    if instructions:
        base_prompt += f"\nInstructions spécifiques : {instructions}\n"
    base_prompt += f"\n---\nEXTRAIT :\n{chunk}\n---\n\nRÉSUMÉ :"
    return base_prompt


def summarize_single_chunk(
    chunk: str,
    doc_type: str = "général",
    instructions: str = "",
    max_tokens: int = 500,
) -> str:
    prompt = build_summary_prompt(chunk, doc_type, instructions)

    kwargs = dict(
        model=MODEL,
        max_completion_tokens=max(max_tokens, 2000),  # marge pour le raisonnement
        messages=[{"role": "user", "content": prompt}],
    )
    if MODEL.startswith("openai/gpt-oss"):
        kwargs["reasoning_effort"] = "low"
    response = get_client().chat.completions.create(**kwargs)
    return (response.choices[0].message.content or "").strip()


def summarize_chunks(
    chunks: List[str],
    doc_type: str = "général",
    instructions: str = "",
    max_tokens_per_chunk: int = 500,
    verbose: bool = True,
) -> List[str]:
    summaries = []
    for i, chunk in enumerate(chunks):
        if verbose:
            print(f"  Résumé chunk {i+1}/{len(chunks)}...")
        summary = summarize_single_chunk(
            chunk,
            doc_type=doc_type,
            instructions=instructions,
            max_tokens=max_tokens_per_chunk,
        )
        summaries.append(summary)
        if verbose:
            print(f"  ✓ Chunk {i+1} résumé ({len(summary)} caractères)")
    return summaries