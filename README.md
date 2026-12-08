# AI Agent Resume Docs

Application web de résumé automatique de documents en français. Elle accepte les fichiers PDF, DOCX et TXT, détecte leur type, applique éventuellement des instructions utilisateur, puis produit un résumé structuré grâce à un modèle Groq et à un pipeline NLP local.

![Stack](https://img.shields.io/badge/Frontend-React%20%7C%20Vite-61DAFB)
![API](https://img.shields.io/badge/API-FastAPI-009688)
![IA](https://img.shields.io/badge/LLM-Groq-F55036)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)

## Fonctionnalités

- Upload par sélection ou glisser-déposer
- Formats supportés : PDF avec texte extractible, DOCX et TXT
- Détection automatique du type de document
- Types disponibles : rapport financier, article scientifique, compte-rendu, contrat juridique, transcription, documentation technique, cours et général
- Résumé abstractif via Groq avec découpage map-reduce pour les documents longs
- Repli automatique vers un résumé extractif si l'API IA est absente ou indisponible
- Instructions personnalisées : nombre de puces, vulgarisation, dates, responsabilités, risques, comparaison des positions et résumé hiérarchique
- Affichage du résumé, copie dans le presse-papiers et nouvelle analyse
- Métriques de qualité calculées côté backend : couverture, concision, compression et ROUGE-1 simplifié

## Architecture

```text
Document PDF / DOCX / TXT
        │
        ▼
Frontend React + Vite :5173
        │ POST multipart /summarize
        ▼
API FastAPI :8000
        ├── Lecture et extraction du texte
        ├── Détection du type de document
        ├── Résumé abstractif Groq / map-reduce
        └── Repli extractif local
                │
                ▼
        Résumé formaté
```

### Structure du projet

```text
AI_Agent_Resume_Docs/
├── api/                    # API FastAPI
│   ├── main.py             # Routes HTTP
│   ├── file_reader.py      # Extraction PDF, DOCX et TXT
│   ├── detect_doc_type.py  # Détection du type de document
│   ├── llm_summarizer.py   # Résumé Groq map-reduce
│   ├── summarizer.py       # Résumé extractif et formatage
│   └── requirements.txt    # Dépendances Docker/API
├── src/                    # Utilitaires NLP de chunking et fusion
├── frontend/               # Interface React + Vite
├── tests/                  # Tests pytest
├── docker-compose.yml      # Orchestration locale
├── requirements.txt        # Dépendances Python de haut niveau
└── requirements-dev.txt    # Dépendances de test
```

## Prérequis

- Python 3.12 recommandé
- Node.js 20+ recommandé
- npm
- Une clé API Groq pour activer le résumé abstractif
- Docker Desktop avec Docker Compose pour le lancement conteneurisé

## Configuration

Copiez le modèle d'environnement fourni :

```bash
cp api/.env.example api/.env
```

Sous Windows PowerShell :

```powershell
Copy-Item api/.env.example api/.env
```

Puis renseignez `api/.env` :

```dotenv
GROQ_API_KEY=votre_cle_groq
SUMMARY_MODEL=openai/gpt-oss-120b
USE_LLM_SUMMARY=1
```

`GROQ_API_KEY` est requise pour l'appel au modèle. Sans clé ou avec `USE_LLM_SUMMARY=0`, l'application continue avec le résumé extractif.

## Installation locale

### 1. Cloner puis entrer dans le projet

```bash
git clone https://github.com/ouazzanitaybiwalae/AI_Agent_Resume_Docs.git
cd AI_Agent_Resume_Docs
```

### 2. Installer les dépendances Python

```bash
python -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -r requirements-dev.txt
```

### 3. Lancer l'API

Depuis la racine du projet :

```bash
python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

API : http://localhost:8000  
Documentation interactive : http://localhost:8000/docs

### 4. Lancer le frontend

Dans un autre terminal :

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

Application : http://localhost:5173

## Lancement avec Docker Compose

Assurez-vous que `api/.env` existe, puis lancez :

```bash
docker compose up --build
```

- Frontend : http://localhost:5173
- API : http://localhost:8000
- Documentation : http://localhost:8000/docs
- Arrêt : `docker compose down`

## Utilisation

1. Déposez un fichier PDF, DOCX ou TXT.
2. Sélectionnez son type ou laissez l'auto-détection choisir.
3. Ajoutez facultativement une instruction en français.
4. Cliquez sur **Résumer**.
5. Consultez, copiez ou recommencez une nouvelle analyse.

Exemples d'instructions :

- `Résumé en 5 puces maximum`
- `Pour un public non-expert`
- `Extrais uniquement les dates et responsabilités`
- `Quels sont les risques mentionnés ?`
- `Compare les positions des auteurs`
- `Résumé hiérarchique en 3 parties`

## API

### Vérifier l'état

```http
GET /health
```

Réponse :

```json
{"status": "ok"}
```

### Résumer un document

```http
POST /summarize
Content-Type: multipart/form-data
```

Champs :

| Champ | Type | Obligatoire | Description |
|---|---|---:|---|
| `file` | fichier | Oui | PDF, DOCX ou TXT |
| `doc_type` | texte | Non | Type métier ou `auto` |
| `instructions` | texte | Non | Consignes de format ou de contenu |

Exemple avec `curl` :

```bash
curl -F "file=@document.pdf" \
     -F "doc_type=auto" \
     -F "instructions=Résumé en 5 puces maximum" \
     http://localhost:8000/summarize
```

Réponse simplifiée :

```json
{
  "filename": "document.pdf",
  "doc_type": "article_scientifique",
  "summary": "...",
  "method": "abstractif",
  "llm_status": "ok",
  "status": "ok"
}
```

## Tests

Exécutez la suite backend sans appeler les tests en ligne du pipeline complet :

```bash
python -m pytest tests --ignore=tests/test_pipeline.py -v
```

Vérifiez aussi le frontend :

```bash
cd frontend
npm run lint
npm run build
```

## Qualité et limites

- Les PDF scannés ou constitués uniquement d'images nécessitent une conversion OCR préalable.
- L'extraction dépend de la structure PDF ; les tableaux complexes peuvent perdre leur mise en page.
- L'auto-détection repose sur des mots-clés et peut se tromper sur des documents ambigus.
- Le résumé et les instructions sont soumis aux limitations et coûts du fournisseur Groq.
- Sans clé Groq, l'application utilise le résumé extractif sans génération linguistique.
