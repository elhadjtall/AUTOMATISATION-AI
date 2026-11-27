import os

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import DocumentContentFormat
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

# On appel le client 
client = DocumentIntelligenceClient(
    endpoint=os.getenv("AZURE_DOCINTEL_ENDPOINT"),
    credential=AzureKeyCredential(os.getenv("AZURE_DOCINTEL_KEY")),
)

# On charge le fichier PDF à analyser
with open("samples/bc_atelier_durand.pdf", "rb") as f:
    poller = client.begin_analyze_document(
        "prebuilt-layout",
        body =f,
        output_content_format=DocumentContentFormat.MARKDOWN,
    )

# On attend la fin de l'analyse
result = poller.result()

# On affiche le texte extrait
print(result.content)
