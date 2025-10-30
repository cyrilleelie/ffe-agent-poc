# Utilise une image Python officielle comme base
FROM python:3.11-slim

# Met à jour les paquets et installe Stockfish
RUN apt-get update && apt-get install -y stockfish

# Définit le répertoire de travail dans le conteneur
WORKDIR /app

# Copie le fichier des dépendances
COPY requirements.txt .

# Installe les dépendances
RUN pip install --no-cache-dir -r requirements.txt

# Copie le reste du code de l'application
COPY ./app /app/app
COPY ./scripts /app/scripts

# Commande pour lancer l'application quand le conteneur démarre
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]