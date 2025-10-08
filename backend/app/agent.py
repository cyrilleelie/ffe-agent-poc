from typing import TypedDict, Literal
from langgraph.graph import StateGraph, END
from . import chess_service

class AgentState(TypedDict):
    """Définit l'état de notre agent."""
    fen: str
    result: dict | None

# --- Définition des nœuds du graphe ---

def call_lichess(state: AgentState):
    """Premier nœud : tente d'appeler Lichess."""
    print("---CALLING LICHESS---")
    fen = state["fen"]
    result = chess_service.get_lichess_moves(fen)
    return {"result": result}

def call_stockfish(state: AgentState):
    """Second nœud : appelé si Lichess ne renvoie rien."""
    print("---LICHESS FAILED, CALLING STOCKFISH---")
    fen = state["fen"]
    result = chess_service.get_stockfish_evaluation(fen)
    return {"result": result}

# --- Définition des arêtes conditionnelles ---

def decide_next_step(state: AgentState) -> Literal["end", "stockfish"]:
    """Décide de la prochaine étape en fonction du résultat de Lichess."""
    if state.get("result"):
        print("---LICHESS SUCCESS, ENDING---")
        return "end" # Le résultat contient des coups, on termine
    print("---LICHESS FAILED, ROUTING TO STOCKFISH---")
    return "stockfish" # Pas de résultat, on passe à Stockfish

# --- Construction du graphe ---

workflow = StateGraph(AgentState)

# Ajout des nœuds
workflow.add_node("lichess_node", call_lichess)
workflow.add_node("stockfish_node", call_stockfish)

# Le point d'entrée est toujours Lichess
workflow.set_entry_point("lichess_node")

# Création de l'arête conditionnelle
workflow.add_conditional_edges(
    "lichess_node",
    decide_next_step,
    {
        "end": END,
        "stockfish": "stockfish_node"
    }
)

# Après Stockfish, le graphe se termine toujours
workflow.add_edge("stockfish_node", END)

# Compilation du graphe
agent_app = workflow.compile()