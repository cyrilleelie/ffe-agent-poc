import os
import googleapiclient.discovery
import googleapiclient.errors

def search_videos(opening_name: str):
    """
    Recherche des vidéos sur YouTube liées à une ouverture d'échecs.
    """
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        print("ERREUR : La clé d'API YouTube n'est pas configurée.")
        return {"error": "YouTube API key is not configured on the server."}

    try:
        # Construit l'objet de service pour l'API YouTube
        youtube = googleapiclient.discovery.build(
            "youtube", "v3", developerKey=api_key)

        # Définit la requête de recherche
        request = youtube.search().list(
            q=f"tutoriel échecs ouverture {opening_name}", # Une requête de recherche efficace
            part="snippet",
            maxResults=5,
            type="video",
            relevanceLanguage="fr" # On privilégie les résultats en français
        )
        
        response = request.execute()

        # Formate les résultats
        videos = []
        for item in response.get("items", []):
            if item.get("id", {}).get("videoId"):
                video_data = {
                    "title": item["snippet"]["title"],
                    "video_id": item["id"]["videoId"],
                    "url": f"https://www.youtube.com/watch?v={item['id']['videoId']}",
                    "thumbnail": item["snippet"]["thumbnails"]["high"]["url"]
                }
                videos.append(video_data)
        
        return videos

    except googleapiclient.errors.HttpError as e:
        print(f"Une erreur HTTP est survenue: {e}")
        return {"error": f"An HTTP error {e.resp.status} occurred: {e.content}"}
    except Exception as e:
        print(f"Une erreur inattendue est survenue: {e}")
        return {"error": "An unexpected error occurred while searching for videos."}