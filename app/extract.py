# --- Imports ---
import json
import os
import sys

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import DocumentContentFormat
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import ValidationError

from app.schemas import PurchaseOrder

load_dotenv()

# --- Instructions données au modèle ---
PROMPT = """Tu extrais les données d'un bon de commande client pour un ERP.
Réponds UNIQUEMENT avec un objet JSON valide, avec ces clés :
- customer_name : la société qui passe la commande (pas le fournisseur)
- order_number
- order_date : format YYYY-MM-DD, ou null
- requested_delivery_date : format YYYY-MM-DD, ou null
- lines : liste d'objets avec reference, description, quantity, unit (unité telle qu'écrite : m², m, pièce... ou null), unit_price, line_total
- total_excl_tax : total HT
Règles : n'invente rien (null si absent), nombres avec un point décimal, sans symbole €."""


def ocr_pdf(pdf_bytes: bytes) -> str:
    """Envoie le contenu d'un PDF (en octets) à Azure et renvoie le texte en Markdown."""
    client = DocumentIntelligenceClient(
        endpoint=os.environ["AZURE_DOCINTEL_ENDPOINT"],
        credential=AzureKeyCredential(os.environ["AZURE_DOCINTEL_KEY"]),
    )
    # body accepte directement les octets du PDF : plus besoin d'ouvrir un fichier ici
    poller = client.begin_analyze_document(
        "prebuilt-layout", body=pdf_bytes, output_content_format=DocumentContentFormat.MARKDOWN
    )
    return poller.result().content


def llm_extract(markdown: str) -> dict:
    """Envoie le Markdown à Groq et renvoie les données sous forme de dictionnaire."""
    client = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": markdown},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    return json.loads(response.choices[0].message.content)


def extract_order(pdf_bytes: bytes) -> tuple[PurchaseOrder, list[str]]:
    """Pipeline complet : PDF -> OCR -> LLM -> validation.
    Renvoie le bon de commande validé et la liste des avertissements métier.
    Lève une ValidationError si le JSON du modèle ne respecte pas le schéma."""
    markdown = ocr_pdf(pdf_bytes)
    data = llm_extract(markdown)
    order = PurchaseOrder.model_validate(data)
    return order, order.check_amounts()


# --- Utilisation en ligne de commande ---
# Ce bloc ne s'exécute QUE si on lance le fichier directement (python -m app.extract ...),
# pas quand l'API importe ce fichier.
if __name__ == "__main__":
    pdf_path = sys.argv[1]

    # On lit le fichier en octets, puis on appelle le même pipeline que l'API
    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    try:
        order, warnings = extract_order(pdf_bytes)
    except ValidationError as e:
        print("Le JSON renvoyé par le modèle n'est pas valide :")
        print(e)
        sys.exit(1)

    print(order.model_dump_json(indent=2))
    if warnings:
        print("\n  À vérifier par un humain :")
        for w in warnings:
            print("  -", w)
    else:
        print("\n Montants cohérents")