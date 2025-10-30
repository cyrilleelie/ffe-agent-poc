from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from urllib.parse import unquote
import chess
import time
from contextlib import asynccontextmanager
from pydantic import BaseModel

# On a besoin de 'utility' pour vérifier si une collection existe
from pymilvus import connections, Collection, utility 
from sentence_transformers import SentenceTransformer

from .agent import agent_app
from . import youtube_service
from . import chess_service
from .knowledge_data import KNOWLEDGE_BASE

# --- CONFIGURATION ---
MILVUS_HOST = "milvus-standalone"
MILVUS_PORT = "19530"
COLLECTION_NAME = "chess_openings"
MODEL_NAME = 'all-MiniLM-L6-v2'

# --- Variables globales ---
embedding_model = None
milvus_collection = None

# On définit un modèle pour les données attendues dans le cas d'un appel pour validation d'un coup
class MoveRequest(BaseModel):
    fen: str
    source: str
    target: str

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

# --- AJOUT DE LA CONFIGURATION CORS ---
origins = [
    "http://localhost:4200",
    "http://localhost:4201"# L'adresse de notre application Angular
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"], # Autorise toutes les méthodes (GET, POST, etc.)
    allow_headers=["*"], # Autorise tous les headers
)
# --- FIN DE LA CONFIGURATION CORS ---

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

@app.post("/api/v1/play-move")
async def play_move(request: MoveRequest):
    """
    Valide un coup en utilisant le service expert et retourne la nouvelle position.
    """
    move_uci = f"{request.source}{request.target}"
    
    # On délègue TOUT le travail à notre expert
    new_fen = chess_service.validate_and_play_move(request.fen, move_uci)
    
    # On se contente de vérifier le résultat et de renvoyer la bonne réponse HTTP
    if new_fen:
        return {"is_legal": True, "new_fen": new_fen}
    else:
        raise HTTPException(status_code=400, detail="Illegal move")

@app.get("/api/v1/context/{search_term}")
async def get_context(search_term: str):
    """
    Recherche un contexte pertinent avec un système de mots-clés.
    """
    # --- NOUVELLE LOGIQUE DE RECHERCHE PAR MOTS-CLÉS ---
    print(f"Attempting keyword search for: {search_term}")
    normalized_search_term = search_term.lower()

    for item in KNOWLEDGE_BASE:
        for keyword in item["keywords"]:
            # Si un de nos mots-clés est dans le nom de l'ouverture de Lichess...
            if keyword.lower() in normalized_search_term:
                print(f"Keyword match found: '{keyword}' in '{search_term}'")
                return {
                    "opening_name": item["name"],
                    "text": item["text"],
                    "source": "keyword_match"
                }

    # --- RECHERCHE VECTORIELLE EN FALLBACK (ne change pas) ---
    print("No keyword match, falling back to vector search.")
    if not embedding_model or not milvus_collection:
        raise HTTPException(status_code=503, detail="Service not ready.")

    search_vector = embedding_model.encode(search_term)
    # ... le reste de la fonction est identique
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
        "distance": best_hit.distance,
        "source": "vector_search"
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