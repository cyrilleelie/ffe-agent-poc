from fastapi import FastAPI, HTTPException
from urllib.parse import unquote
import chess
import time
from contextlib import asynccontextmanager

# On a besoin de 'utility' pour vérifier si une collection existe
from pymilvus import connections, Collection, utility 
from sentence_transformers import SentenceTransformer

from .agent import agent_app
from . import youtube_service

# --- CONFIGURATION ---
MILVUS_HOST = "milvus-standalone"
MILVUS_PORT = "19530"
COLLECTION_NAME = "chess_openings"
MODEL_NAME = 'all-MiniLM-L6-v2'

# --- Variables globales ---
embedding_model = None
milvus_collection = None

# --- Lifespan Manager ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    global embedding_model, milvus_collection
    
    print("Application startup: Loading models and connecting to services...")
    embedding_model = SentenceTransformer(MODEL_NAME)
    print("-> Embedding model loaded.")

    # Connexion à Milvus (avec la boucle de re-essai)
    # ... (le code de connexion reste le même)
    max_retries = 5
    retry_delay = 10
    connected = False
    for attempt in range(max_retries):
        try:
            print(f"Connecting to Milvus (Attempt {attempt + 1}/{max_retries})...")
            connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)
            connected = True
            print("-> Successfully connected to Milvus.")
            break
        except Exception as e:
            print(f"-> Failed to connect to Milvus: {e}")
            if attempt < max_retries - 1:
                print(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                print("-> Could not connect to Milvus after several attempts.")
    
    # *** NOUVELLE LOGIQUE CI-DESSOUS ***
    # Si la connexion à Milvus a réussi, on essaie de charger la collection
    if connected:
        # On vérifie si la collection existe AVANT d'essayer de la charger
        if utility.has_collection(COLLECTION_NAME):
            print(f"Found collection '{COLLECTION_NAME}'. Loading it...")
            milvus_collection = Collection(COLLECTION_NAME)
            milvus_collection.load()
            print("-> Collection loaded successfully.")
        else:
            # Si elle n'existe pas, on affiche un avertissement mais l'app ne crashe pas
            print(f"[WARNING] Collection '{COLLECTION_NAME}' not found. Please run the ingestion script.")
            milvus_collection = None # On s'assure qu'elle est None
    
    yield
    
    # Code d'arrêt
    print("Application shutdown: Disconnecting from services...")
    if connected:
        connections.disconnect("default")
        print("-> Disconnected from Milvus.")

app = FastAPI(lifespan=lifespan)

# --- Endpoints ---
# ... (L'endpoint /healthcheck reste le même)
@app.get("/api/v1/healthcheck")
def health_check():
    return {"status": "ok", "message": "Backend is running! ✅"}

@app.get("/api/v1/analyse/{fen_str:path}")
async def analyse_position(fen_str: str):
    # ... (Cet endpoint reste le même)
    fen = unquote(fen_str)
    board = chess.Board()
    try:
        board.set_fen(fen)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid FEN string provided.")
    inputs = {"fen": fen}
    final_state = agent_app.invoke(inputs)
    return final_state.get("result")

@app.get("/api/v1/context/{search_term}")
async def get_context(search_term: str):
    # On améliore le message d'erreur si la collection n'est pas chargée
    if not milvus_collection:
        raise HTTPException(status_code=503, detail=f"Service is running, but the Milvus collection '{COLLECTION_NAME}' is not loaded. Please run the ingestion script.")

    # Le reste de la fonction est inchangé
    search_vector = embedding_model.encode(search_term)
    search_params = {"metric_type": "L2", "params": {"nprobe": 10}}
    results = milvus_collection.search(
        data=[search_vector],
        anns_field="embedding",
        param=search_params,
        limit=1,
        output_fields=["opening_name", "text"]
    )
    if not results or not results[0]:
        return {"error": "No context found."}
    best_hit = results[0][0]
    return {
        "opening_name": best_hit.entity.get("opening_name"),
        "text": best_hit.entity.get("text"),
        "distance": best_hit.distance
    }
    
@app.get("/api/v1/videos/{opening_name}")
async def get_videos(opening_name: str):
    """
    Recherche et retourne des vidéos YouTube pertinentes pour une ouverture.
    """
    videos = youtube_service.search_videos(opening_name)
    if "error" in videos:
        raise HTTPException(status_code=500, detail=videos["error"])
    return videos