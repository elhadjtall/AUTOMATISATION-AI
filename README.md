# OrderFlow AI : extraction automatisée de bons de commande

Une API qui transforme un **bon de commande PDF** (n'importe quelle mise en page) en **données JSON validées**, prêtes à être intégrées dans un ERP.

Le projet vient d'un besoin réel en entreprise industrielle : les commandes clients arrivent par e-mail en PDF, dans des formats tous différents, et sont saisies à la main dans l'ERP. OrderFlow automatise cette lecture, tout en signalant les cas douteux à un humain plutôt que de les intégrer aveuglément.

> Les bons de commande du dossier `samples/` sont **fictifs**.

---

## Comment ça marche

```
PDF ──▶ OCR ──▶ LLM ──▶ Validation ──▶ JSON
        Azure     Groq     Pydantic +
        Document  (gpt-oss contrôles
        Intelli-  -20b)    métier
        gence
```

1. **OCR** : Azure Document Intelligence (modèle `prebuilt-layout`) lit le PDF et le convertit en Markdown, en gardant la structure des tableaux.
2. **Extraction** : un LLM transforme ce Markdown en JSON structuré (client, numéro de commande, lignes, totaux), avec une sortie JSON imposée.
3. **Validation** : le JSON est validé par des modèles **Pydantic** (types, champs obligatoires, quantités positives), puis par des **contrôles métier** :
   - pour chaque ligne, quantité × prix unitaire = montant de la ligne ;
   - la somme des lignes = total HT.
4. **Résultat** : si un contrôle échoue, la commande est renvoyée avec `needs_review: true` et la liste des anomalies, pour une **vérification humaine**. Un LLM peut se tromper : le code ne lui fait pas confiance aveuglément.

---

## Stack technique

| Domaine | Outils |
|---|---|
| API | Python 3.13, FastAPI, Pydantic |
| OCR | Azure Document Intelligence |
| LLM | API Groq (compatible OpenAI), modèle `openai/gpt-oss-20b` |
| Conteneurs | Docker (image `python:3.13-slim`, utilisateur non-root), Docker Compose |
| Cloud | Azure Container Apps, Azure Container Registry, identité managée, secrets |

---

## Lancer le projet

### Prérequis
- Docker et Docker Compose
- Une ressource **Azure Document Intelligence** (l'offre gratuite F0 suffit)
- Une clé d'API **Groq** (offre gratuite)

### Configuration
Copiez le fichier d'exemple et renseignez vos clés :
```bash
cp .env.example .env
```
Le fichier `.env` est ignoré par Git et par Docker : les secrets ne sont jamais dans le code ni dans l'image.

### Démarrage
```bash
docker compose up --build
```
L'API est disponible sur `http://localhost:8000`, et sa documentation interactive sur `http://localhost:8000/docs`.

### Tester
```bash
curl http://localhost:8000/health

curl -F "file=@samples/bc_atelier_durand.pdf" http://localhost:8000/extract
```

---

## Endpoints

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/health` | Vérifie que l'API répond |
| `POST` | `/extract` | Reçoit un PDF et renvoie la commande extraite |

**Codes de réponse de `/extract` :**
- `200` : commande extraite (avec `needs_review` et les éventuelles anomalies)
- `400` : le fichier n'est pas un PDF
- `422` : le document n'est pas un bon de commande exploitable
- `502` : erreur d'un service externe (OCR ou LLM)

### Exemple : commande avec une anomalie
Le fichier `samples/bc_bati_ouest_erreur.pdf` contient une erreur volontaire sur la ligne 2 (150 × 3,10 = 465, mais 500 est indiqué). L'API la détecte :

```json
{
  "order": { "...": "client, numéro de commande, lignes, totaux" },
  "warnings": [
    "Ligne 2 : 150.0 x 3.1 = 465.0, mais le montant lu est 500.0"
  ],
  "needs_review": true
}
```

La commande est bien extraite, mais elle n'est pas intégrée telle quelle : l'incohérence est signalée pour une vérification humaine.

---

## Choix techniques

- **Pourquoi un OCR avant le LLM ?** L'OCR d'Azure restitue fidèlement les tableaux en Markdown. Le LLM n'a plus qu'à comprendre une structure de texte, ce qui le rend plus fiable et moins coûteux que l'envoi d'images.
- **Comparaison des fournisseurs de LLM**, sur des critères mesurés :
  - **Mistral en local avec Ollama** : les données ne quittent pas la machine, mais environ 2,5 tokens par seconde sur un PC sans GPU, trop lent pour un usage réel ;
  - **API Mistral** : performante, mais payante ;
  - **Groq** : rapide, offre gratuite et API compatible OpenAI, retenu pour ce projet.

  Ollama reste disponible dans `docker-compose.yml` (profil `local-llm`) pour un usage où la confidentialité prime.
- **Validation en deux niveaux** : Pydantic garantit la forme des données, les contrôles métier garantissent leur cohérence. C'est ce qui protège l'ERP des erreurs ou hallucinations du LLM.
- **Sécurité** : secrets dans des variables d'environnement (jamais commités), image Docker avec un utilisateur non-root, secrets Azure Container Apps et identité managée pour accéder au registre.

---

## Déploiement sur Azure

L'API a été déployée sur **Azure Container Apps** avec Azure CLI :
- image construite et poussée dans **Azure Container Registry** ;
- clés stockées comme **secrets** de l'application ;
- accès au registre par **identité managée** (sans mot de passe) ;
- **mise à l'échelle à zéro** quand l'API ne reçoit pas de requêtes, pour limiter les coûts.

---

## Pistes d'amélioration

- Un pipeline CI/CD (tests, construction de l'image, déploiement automatique)
- Des tests automatisés sur un jeu de bons de commande annotés, pour mesurer la précision de l'extraction
- La connexion directe à un ERP (par exemple Odoo) pour créer les commandes

---

## Auteur

**Elhadj Oumar Tall** : développeur full stack et DevOps
