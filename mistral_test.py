import os

from dotenv import load_dotenv
from mistralai.client import Mistral

# On charge les variables d'environnement depuis le fichier .env
load_dotenv()

# On appel le client
client = Mistral(api_key=os.getenv("MISTRAL_API_KEY"))

# On vérifier la réponse du modèle Mistral
response = client.chat.complete(
    model="mistral-small-latest",
    messages=[
        {"role": "user", "content": "Répond en une phrase : A quoi sert le modèle Mistral ?"},
    ],
)

# On affiche le texte extrait
print(response.choices[0].message.content)
print("Tokens utilisés :", response.usage.total_tokens)