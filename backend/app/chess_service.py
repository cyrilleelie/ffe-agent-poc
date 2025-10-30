import chess
from stockfish import Stockfish
import requests

# Initialise Stockfish. Le chemin est celui où apt-get l'installe dans le conteneur.
stockfish = Stockfish(path="/usr/games/stockfish")

def get_lichess_moves(fen: str):
    """Interroge l'API de Lichess pour obtenir les coups théoriques."""
    try:
        response = requests.get(
            "https://explorer.lichess.ovh/lichess",
            params={"fen": fen, "moves": 12}
        )
        response.raise_for_status()
        data = response.json()
        
        # On s'assure que la clé "moves" existe et est une liste
        moves_list = data.get("moves", [])
        if not moves_list:
            return None

        # On traite la liste de coups de manière très sécurisée
        processed_moves = []
        for move in moves_list:
            # On vérifie que chaque 'move' est bien un dictionnaire
            if isinstance(move, dict):
                processed_moves.append({
                    "san": move.get("san", "N/A"),
                    "uci": move.get("uci", "N/A"),
                    "average_rating": move.get("averageRating"),
                    "white_wins": move.get("white"),
                    "draws": move.get("draws"),
                    "black_wins": move.get("black")
                })

        return {
            "source": "lichess",
            "opening_name": (data.get("opening") or {}).get("name", "Unknown Opening"),
            "moves": processed_moves
        }
        
    except requests.RequestException as e:
        print(f"Error calling Lichess API: {e}")
        return None

def get_stockfish_evaluation(fen: str):
    """Obtient l'évaluation de la position par Stockfish."""
    if not stockfish.is_fen_valid(fen):
        return {"error": "Invalid FEN string"}
    
    stockfish.set_fen_position(fen)
    
    evaluation = stockfish.get_evaluation()
    best_move = stockfish.get_best_move()
    
    return {
        "source": "stockfish",
        "evaluation_type": evaluation["type"],
        "value_cp": evaluation["value"], # en centipawns
        "best_move_uci": best_move
    }
    
def validate_and_play_move(fen: str, move_uci: str) -> str | None:
    """
    Tente de jouer un coup sur un échiquier.
    - Retourne la nouvelle FEN si le coup est légal.
    - Retourne None si le coup est illégal.
    """
    try:
        board = chess.Board(fen)
        move = chess.Move.from_uci(move_uci)
        
        # C'est ici que la validation de la légalité a lieu
        if move in board.legal_moves:
            board.push(move)
            return board.fen()
        else:
            # Le coup est syntaxiquement correct, mais pas légal dans cette position
            return None
            
    except ValueError:
        # Le coup est syntaxiquement incorrect (ex: "e2e9")
        return None