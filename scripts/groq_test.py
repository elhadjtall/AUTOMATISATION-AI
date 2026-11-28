import os 

from dotenv import load_dotenv
from openai import OpenAI

# On charge les variables d'environnement depuis le fichier .env
load_dotenv()

# On appel le client
openai = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)
#  On vérifier la réponse du modèle Groq
response = openai.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=[
        {"role": "user", "content": "Répond en une phrase : A quoi sert le modèle Groq ?"},
    ],
)

# On affiche le texte extrait
print(response.choices[0].message.content)
print("Tokens utilisés :", response.usage.total_tokens)