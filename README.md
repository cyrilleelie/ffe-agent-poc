# Agent IA pour l'Apprentissage des Ouvertures d'Échecs (POC)

Ce projet est un Proof of Concept (POC) réalisé pour la Fédération Française des Échecs (FFE). L'objectif est de développer un agent intelligent capable d'accompagner les jeunes espoirs dans l'apprentissage des ouvertures aux échecs.

L'application fournit une analyse en temps réel de la position de jeu, en combinant des bases de données théoriques, un moteur d'analyse, une base de connaissances contextuelles et des recommandations vidéo.

## Fonctionnalités

-   **Échiquier Interactif :** Interface d'échecs complète permettant de jouer des coups.
    
-   **Validation des Coups :** Gestion des coups légaux et illégaux (avec retour visuel).
    
-   **Gestion de l'Historique :** Boutons "Annuler" (Undo), "Rétablir" (Redo) et "Réinitialiser" la partie.
    
-   **Indicateur de Trait :** Affiche quel joueur doit jouer (Blancs ou Noirs).
    
-   **Analyse de Position Hybride (via LangGraph) :**
    
    -   **Si la position est "théorique" :** Affiche le nom de l'ouverture et les coups les plus joués, issus de la base de données Lichess.
        
    -   **Si la position est "hors-théorie" :** Affiche l'évaluation du moteur Stockfish et son meilleur coup.
        
-   **Base de Connaissances (RAG) :**
    
    -   Affiche une description détaillée en français de l'ouverture reconnue (via Milvus).
        
    -   Gère les noms d'ouvertures génériques (ex: "King's Pawn Game") en proposant une liste des suites possibles.
        
-   **Recommandations Vidéo :**
    
    -   Recherche et affiche des vidéos YouTube pertinentes en français, correspondant à l'ouverture identifiée.
        
    -   Lecteur vidéo intégré qui s'affiche dans une colonne dédiée au clic.
        

## Architecture

Le projet est entièrement conteneurisé avec Docker et orchestré par Docker Compose.

L'architecture repose sur un frontend statique (servi par NGINX) qui communique avec un backend FastAPI. Le backend orchestre lui-même les appels à des services de données (Stockfish, Milvus) et des API externes (Lichess, YouTube).

### Services Docker

1.  **`backend`** : (Python/FastAPI) Le cerveau de l'application.
    
    -   `main.py` : Point d'entrée de l'API, gère les routes (`/analyse`, `/context`, `/videos`), le CORS, et la connexion à Milvus.
        
    -   `agent.py` : Agent (LangGraph) qui orchestre la logique de décision (Lichess ou Stockfish ?).
        
    -   `chess_service.py` : "Expert" qui communique avec l'API Lichess et le moteur Stockfish.
        
    -   `youtube_service.py` : "Expert" qui communique avec l'API YouTube.
        
    -   `knowledge_data.py` : Base de connaissances statique (noms, mots-clés, descriptions des ouvertures).
        
    -   `scripts/ingest_data.py` : Script pour peupler la base Milvus avec les données de `knowledge_data.py`.
        
2.  **`frontend`** : (NGINX) Service web très léger qui sert l'interface utilisateur statique (`index.html`, `app.js`, `styles.css`).
    
3.  **`milvus-standalone`** : La base de données vectorielle utilisée pour la recherche de similarité sémantique (RAG) sur le contexte des ouvertures.
    
4.  **`minio`** : Dépendance de Milvus. Système de stockage objet (similaire à S3) pour les données brutes de Milvus.
    
5.  **`etcd`** : Dépendance de Milvus. Base de données clé-valeur pour la gestion des métadonnées de Milvus.
    

## Technologies Utilisées

-   **Backend :** Python, FastAPI, LangGraph, Pydantic
    
-   **Analyse Échecs :** Stockfish, API Lichess, `python-chess`
    
-   **Base de Données (RAG) :** Milvus
    
-   **Frontend :** HTML5, CSS3, JavaScript (ES6 Modules)
    
-   **Librairie JS :** `cm-chessboard`, `chess.js`
    
-   **Infrastructure :** Docker, Docker Compose, Nginx
    

## 🚀 Installation et Lancement

Suivez ces étapes pour lancer le projet complet en local.

### 1\. Prérequis

-   [Docker](https://www.docker.com/products/docker-desktop/ "null") et Docker Compose (inclus dans Docker Desktop)
    
-   [Git](https://git-scm.com/ "null")
    
-   Une **clé d'API YouTube Data v3**. [Comment l'obtenir](https://developers.google.com/youtube/v3/getting-started "null")
    

### 2\. Configuration Initiale

1.  **Cloner le dépôt :**
    
        git clone https://github.com/cyrilleelie/ffe-agent-poc.git
        cd ffe-agent-poc
        
    
2.  **Configurer la clé d'API Youtube :**
    
    -   Allez dans le dossier `backend/`.
        
    -   Créez un fichier nommé `.env`.
        
    -   Ajoutez la ligne suivante dans ce fichier en remplaçant par votre clé :
        
            YOUTUBE_API_KEY=VOTRE_CLE_API_PERSONNELLE_ICI
            
        

### 3\. Lancement de l'Application

1.  **Construire et lancer les conteneurs :**
    
    -   Assurez-vous que Docker Desktop est en cours d'exécution.
        
    -   À la racine du projet, lancez :
        
            docker compose up --build -d
            
        
    -   La première construction sera longue, car Docker doit télécharger les images de Python, Milvus, Nginx, et installer toutes les dépendances.
        
2.  **Peupler la base de données Milvus (Action Manuelle) :**
    
    -   Une fois les conteneurs démarrés, vous devez exécuter le script d'ingestion. C'est une étape **obligatoire** pour que la section "À propos" fonctionne.
        
            docker compose exec backend python scripts/ingest_data.py
            
        
    -   _(Note : Si vous modifiez `backend/app/knowledge_data.py` à l'avenir, vous devrez relancer `docker compose up --build -d` puis cette commande d'ingestion.)_
        

### 4\. Accéder à l'application

-   Frontend (Application) :
    
    Ouvrez votre navigateur et allez sur : http://localhost:4200
    
    (Note : Le port est 4200 pour la version HTML, ou 4201 pour la version React si vous l'avez configurée).
    
-   Backend (Documentation API) :
    
    Pour tester les endpoints du backend directement, ouvrez : http://localhost:8000/docs