# Image du service VéloCité : API FastAPI + modèle entraîné pendant la construction.
FROM python:3.12-slim

# Pas de fichiers .pyc, journaux affichés tout de suite (docker logs)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements.txt

# Puis le projet (voir .dockerignore : ni .venv, ni models, ni data/processed, ni .git)
COPY . .

# models/ n'est pas dans Git : on rejoue la chaîne complète (md5, prepare, train, evaluate).
# Si les données ont changé, run.sh échoue et l'image n'est pas construite.
RUN ./run.sh

# Bonus : le service ne tourne pas en root (preuve : docker exec <conteneur> whoami -> velocite)
RUN useradd --create-home --uid 1000 velocite
USER velocite

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
