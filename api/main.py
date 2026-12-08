# api/main.py
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from typing import Optional
import sys
import os

# Ajouter le dossier api au path pour les imports
sys.path.append(os.path.dirname(__file__))

from file_reader import read_file
from summarizer import summarize_text
from detect_doc_type import detect_doc_type
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
allowed_origins = [origin.strip() for origin in cors_origins.split(",") if origin.strip()]
allow_all_origins = "*" in allowed_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all_origins else allowed_origins,
    allow_credentials=False if allow_all_origins else True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_UPLOAD_SIZE_BYTES = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50")) * 1024 * 1024

@app.get("/")
def hello():
    return {"message": "API opérationnelle"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/summarize")
async def summarize(
    file: UploadFile = File(...),
    doc_type: Optional[str] = Form(None),
    instructions: Optional[str] = Form(""),
    output_format: Optional[str] = Form("structuré"),
):
    if file.size is not None and file.size > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Le fichier dépasse la taille maximale autorisée de {MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} Mo.",
        )

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Le fichier dépasse la taille maximale autorisée de {MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} Mo.",
        )

    try:
        text = read_file(content, file.filename)
    except ValueError as e:
        return {"error": str(e)}

    if file.filename.endswith(".pdf") and len(text) < 500:
            return {
                "filename": file.filename,
                "warning": "⚠️ L'extraction du PDF a échoué. Le document contient peut-être des images ou une mise en page complexe. Pour un meilleur résultat, convertissez le PDF en TXT.",
                "summary": "Impossible d'extraire le texte de ce PDF. Veuillez convertir le fichier en TXT.",
                "status": "warning"
            }

    if not doc_type or doc_type == "général" or doc_type == "auto":
        doc_type = detect_doc_type(text)
        print(f"Type détecté : {doc_type}")

    info = {}
    summary = summarize_text(
        text=text,
        doc_type=doc_type,
        instructions=instructions,
        output_format=output_format,
        info=info,
    )

    return {
        "filename": file.filename,
        "doc_type": doc_type,
        "summary": summary,
        "method": info.get("method"),
        "llm_status": info.get("llm_status"),
        "status": "ok"
    }
