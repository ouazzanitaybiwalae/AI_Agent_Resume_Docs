# api/detect_doc_type.py
"""
Détection automatique du type de document.

Ancienne version : un seul mot-clé trouvé (en sous-chaîne) suffisait à décider,
et le type « financier » était testé en premier. Un cours contenant « actif »
(« big data actif ») ou « passif » (« archivage passif ») était donc classé
rapport financier.

Nouvelle version :
  - mots-clés cherchés comme mots entiers (pas en sous-chaîne) ;
  - plusieurs mots-clés DIFFÉRENTS requis (MIN_DISTINCT) ;
  - mots ambigus (actif, passif, marge, bilan, api, article...) supprimés ;
  - un cours / support pédagogique est reconnu en premier ;
  - en cas de doute : "general".
"""
import re

MIN_DISTINCT = 3

# Signaux d'un cours / support pédagogique (testés avant tous les autres types).
COURS = [
    "filière", "semestre", "professeur", "pr.", "enseignant", "étudiants",
    "support de cours", "plan du cours", "objectifs pédagogiques",
    "travaux pratiques", "chapitre", "polycopié", "tp", "module",
    "a.u.", "année universitaire", "exercice", "cours de", "cours :",
    "école", "ecole", "université", "département",
]

KEYWORDS = {
    "rapport_financier": [
        "chiffre d'affaires", "résultat net", "ebitda", "ebe", "cagr",
        "compte de résultat", "marge brute", "marge nette", "marge opérationnelle",
        "capitaux propres", "trésorerie nette", "dette nette", "dette financière",
        "dividende", "dividendes", "résultat d'exploitation", "total du bilan",
        "bilan consolidé", "total bilan",
    ],
    "article_scientifique": [
        "méthodologie", "hypothèse", "hypothèses", "revue de littérature",
        "abstract", "échantillon", "p-value", "et al", "doi", "protocole expérimental",
        "résultats expérimentaux", "références bibliographiques", "mots-clés",
    ],
    "compte_rendu_reunion": [
        "ordre du jour", "compte rendu", "compte-rendu", "procès-verbal",
        "assigné", "assignée", "point bloquant", "prochaine réunion",
        "participants", "présents", "absents", "décisions prises",
        "actions à mener", "relevé de décisions",
    ],
    "contrat_juridique": [
        "clause", "clauses", "parties", "signataire", "signataires",
        "obligations", "conditions générales", "cgv", "le présent contrat",
        "résiliation", "juridiction", "préambule", "tribunal compétent",
    ],
    "transcription_audio": [
        "transcription", "intervenant", "intervenante", "désaccord",
        "enregistrement", "interviewer", "speaker", "[inaudible]",
    ],
    "documentation_technique": [
        "installation", "prérequis", "configuration", "dépannage",
        "sudo", "endpoint", "endpoints", "pip install", "npm install",
        "docker run", "variables d'environnement", "readme",
    ],
}

_TIMESTAMP = re.compile(r"(?<!\d)\d{1,2}:\d{2}(?::\d{2})?(?!\d)")


def _count_distinct(text_lower: str, words) -> int:
    """Nombre de mots-clés différents présents, en mots entiers."""
    found = 0
    for w in words:
        if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", text_lower):
            found += 1
    return found


def score_doc_types(text: str) -> dict:
    """Retourne le nombre de mots-clés distincts trouvés par type (utile pour debug)."""
    low = text.lower()
    scores = {"cours": _count_distinct(low, COURS)}
    for doc_type, words in KEYWORDS.items():
        scores[doc_type] = _count_distinct(low, words)
    # Beaucoup d'horodatages (12:03, 00:41:10...) = transcription
    if len(_TIMESTAMP.findall(low)) >= 8:
        scores["transcription_audio"] += MIN_DISTINCT
    return scores


def detect_doc_type(text: str) -> str:
    """Détecte automatiquement le type de document basé sur le contenu du texte."""
    scores = score_doc_types(text)

    # Un cours (même sur le cloud, la finance ou l'IA) n'est pas un document métier.
    if scores["cours"] >= MIN_DISTINCT:
        return "cours"

    best_type, best_score = "general", 0
    for doc_type in KEYWORDS:  # l'ordre sert de départage en cas d'égalité
        if scores[doc_type] > best_score:
            best_type, best_score = doc_type, scores[doc_type]

    return best_type if best_score >= MIN_DISTINCT else "general"
