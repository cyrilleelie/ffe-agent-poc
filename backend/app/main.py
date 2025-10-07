from fastapi import FastAPI

# Crée une instance de l'application FastAPI
app = FastAPI()

# Définit une route pour vérifier que le service est en ligne
@app.get("/api/v1/healthcheck")
def health_check():
    """
    Endpoint simple pour vérifier la santé du service.
    """
    return {"status": "ok", "message": "Backend is running! ✅"}