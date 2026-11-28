# --- Imports ---
import json  # pour convertir le texte JSON en dictionnaire Python (et inversement)
import os    # pour lire les variables d'environnement (nos clés)

# SDK Azure Document Intelligence (l'OCR)
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import DocumentContentFormat
from azure.core.credentials import AzureKeyCredential
from pydantic import ValidationError    # Erreur levée si les données ne respectent pas le schéma défini
from app.schemas import PurchaseOrder    # Le schéma principal représentant le bon de commande


from dotenv import load_dotenv  # pour charger le fichier .env
from openai import OpenAI       # client compatible OpenAI, utilisé ici pour Groq

# Charge les clés du fichier .env dans les variables d'environnement
load_dotenv()

# --- Instructions données au modèle (le "prompt système") ---
# On décrit précisément le JSON attendu et les règles à respecter.
PROMPT = """Tu extrais les données d'un bon de commande client pour un ERP.
Réponds UNIQUEMENT avec un objet JSON valide, avec ces clés :
- customer_name : la société qui passe la commande (pas le fournisseur)
- order_number
- order_date : format YYYY-MM-DD, ou null
- requested_delivery_date : format YYYY-MM-DD, ou null
- lines : liste d'objets avec reference, description, quantity, unit (unité telle qu'écrite : m², m, pièce... ou null), unit_price, line_total
- total_excl_tax : total HT
Règles : n'invente rien (null si absent), nombres avec un point décimal, sans symbole €."""


def ocr_pdf(path):
    """Envoie un PDF à Azure Document Intelligence et renvoie son contenu en Markdown."""
    # Connexion à notre ressource Azure (endpoint + clé lus dans .env)
    client = DocumentIntelligenceClient(
        endpoint=os.environ["AZURE_DOCINTEL_ENDPOINT"],
        credential=AzureKeyCredential(os.environ["AZURE_DOCINTEL_KEY"]),
    )
    # Ouverture du PDF en lecture binaire ("rb"), car un PDF n'est pas du texte
    with open(path, "rb") as f:
        # Lance l'analyse avec le modèle "prebuilt-layout" (texte + tableaux),
        # et demande le résultat en Markdown, plus facile à lire pour un LLM
        poller = client.begin_analyze_document(
            "prebuilt-layout", body=f, output_content_format=DocumentContentFormat.MARKDOWN
        )
    # L'analyse est asynchrone : result() attend la fin puis renvoie le résultat
    return poller.result().content


def llm_extract(markdown):
    """Envoie le Markdown au LLM (Groq) et renvoie les données sous forme de dictionnaire."""
    # Client OpenAI redirigé vers les serveurs de Groq grâce à base_url
    client = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",  # identifiant exact du modèle chez Groq
        messages=[
            {"role": "system", "content": PROMPT},  # les instructions (le "comment")
            {"role": "user", "content": markdown},  # le document à traiter (le "quoi")
        ],
        response_format={"type": "json_object"},  # force une réponse en JSON valide
        temperature=0,  # réponses les plus stables possible, idéal pour de l'extraction
    )
    # Le modèle renvoie du texte JSON : on le convertit en dictionnaire Python
    return json.loads(response.choices[0].message.content)


# --- Programme principal ---
import sys

# Le chemin du PDF est passé en argument : python extrait_order.py samples/xxx.pdf
pdf_path = sys.argv[1]

markdown = ocr_pdf(pdf_path)
data = llm_extract(markdown)

try:
    # Validation : Pydantic vérifie les types, les champs obligatoires et les valeurs
    order = PurchaseOrder.model_validate(data)
except ValidationError as e:
    print("❌ Le JSON renvoyé par le modèle n'est pas valide :")
    print(e)
    sys.exit(1)

print(order.model_dump_json(indent=2))

# Contrôles métier : on ne rejette pas la commande, on la signale pour vérification humaine
warnings = order.check_amounts()
if warnings:
    print("\n❌ Montants non cohérents, À vérifier par un humain :")
    for w in warnings:
        print("  -", w)
else:
    print("\n✅ Montants cohérents")