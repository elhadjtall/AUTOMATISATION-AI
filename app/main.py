from fastapi import FastAPI, File, UploadFile, HTTPException
from pydantic import ValidationError

from app.extract import extract_order

#  Création de l'application FastAPI. Le titre apparait dans la documentation automatique (Swagger UI)
app = FastAPI(title="OrderFlow API", description="Extraction de bons de commande PDF vers un ERP")

# Définition d'un endpoint POST pour l'upload de fichiers PDF
@app.get("/health")
def health():
    """Vérifie que l'API répond. Utilie plus tard pour Azure (sonde de santé)."""
    return {"status": "ok"}

# Endoinpt POST pour l'extration de données depuis un PDF
@app.post("/extract")
async def extract(file: UploadFile = File(...)):
    """Reçois un PDF et renvoie le bon de commande extrait + les avertissements métier éventuels."""
    # 1. On refuse tout ce qui n'est un PDF (erreur 400 = mauvaise requête)
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Le fichier doit être un PDF")

    # 2. On lit le contenu du PDF en octets
    pdf_bytes = await file.read()

    # 3. On extrait le bon de commande et les avertissements métier
    try:
        order, warnings = extract_order(pdf_bytes)
    except ValidationError as e:
        # Le modèle a renvoyé un JSON qui ne correspond pas au schéma Pydantic : on renvoie une erreur 422 (Unprocessable Entity)
        raise HTTPException(status_code=422, detail=f"Le JSON renvoyé par le modèle n'est pas valide : {e}")

    except Exception as e:
        # Toute autre erreur (Azure, Groq, etc.) : on renvoie une erreur 500 (Internal Server Error)
        raise HTTPException(status_code=502, detail=f"Erreur lors de l'extraction : {e}")

    # 4. On renvoie le bon de commande et les avertissements métier éventuels
    return {
        "order": order,
        "warnings": warnings,
        "needs_review": len(warnings) > 0,  # True si la liste des avertissements n'est pas vide
    }