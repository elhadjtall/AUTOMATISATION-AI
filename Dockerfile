FROM python:3.13-slim

#  Pas de fichiers .pyc, et logs affichés immédiatement (utilise dans Azure )
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Dossier de travail à l'intérieur du conteneur
WORKDIR /code

# Copie des fichiers  du requirements.txt et installe les dépendances
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

#  On copie le code de l'application dans le conteneur
COPY app/ app/

# Sécurité : on n'exécute pas l'application en tant qu'administrateur (root)
RUN useradd --create-home appuser
USER appuser

# Expose le port 8000 de l'API FastAPI
EXPOSE 8000

# Commande pour lancer l'application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]