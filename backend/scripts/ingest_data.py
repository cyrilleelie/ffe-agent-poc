import sys
import os
from pymilvus import connections, utility, FieldSchema, CollectionSchema, DataType, Collection
from sentence_transformers import SentenceTransformer

# --- CORRECTION CI-DESSOUS ---
# Ajoute le dossier parent ('/app' dans le conteneur) au chemin de recherche de Python
# Cela permet à l'interpréteur de trouver le module 'app.knowledge_data'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.knowledge_data import KNOWLEDGE_BASE

# --- CONFIGURATION ---
MILVUS_HOST = "milvus-standalone"
MILVUS_PORT = "19530"
COLLECTION_NAME = "chess_openings"
MODEL_NAME = 'all-MiniLM-L6-v2' # Modèle d'embedding léger et efficace

# 1. Connexion à Milvus
print("Connecting to Milvus...")
connections.connect("default", host=MILVUS_HOST, port=MILVUS_PORT)

# 2. Définition du schéma de la collection
if utility.has_collection(COLLECTION_NAME):
    print(f"Collection '{COLLECTION_NAME}' already exists. Dropping it.")
    utility.drop_collection(COLLECTION_NAME)

fields = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
    FieldSchema(name="opening_name", dtype=DataType.VARCHAR, max_length=200),
    FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=1000),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=384) # La dimension dépend du modèle
]
schema = CollectionSchema(fields, "Collection of chess openings knowledge")
collection = Collection(COLLECTION_NAME, schema)
print(f"Collection '{COLLECTION_NAME}' created.")

# 3. Préparation du modèle d'embedding
print(f"Loading embedding model '{MODEL_NAME}'...")
model = SentenceTransformer(MODEL_NAME)

# 4. Encodage et insertion des données
print("Encoding and inserting data...")
for item in KNOWLEDGE_BASE:
    name = item["name"]
    text = item["text"]
    embedding = model.encode(text)
    
    data_row = [[name], [text], [embedding]] # Le format d'insertion a changé dans les versions récentes
    collection.insert(data_row)
    print(f"- Inserted '{name}'")

# 5. Création de l'index pour la recherche
print("Creating index for the collection...")
index_params = {
    "metric_type": "L2",
    "index_type": "IVF_FLAT",
    "params": {"nlist": 128}
}
collection.create_index(field_name="embedding", index_params=index_params)
collection.load()
print("Index created and collection loaded. Ingestion complete! ✅")

connections.disconnect("default")