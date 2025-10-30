import { useState } from 'react';
import { Chessboard } from 'react-chessboard';
import { Chess } from 'chess.js';
import './App.css';

// On force TypeScript à ignorer les types du composant
const AnyChessboard = Chessboard as any;

function App() {
  // --- State Management ---
  const [game, setGame] = useState(new Chess());
  const [analysisResult, setAnalysisResult] = useState<any>(null);
  const [contextInfo, setContextInfo] = useState<any>(null);
  const [videoList, setVideoList] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  const BACKEND_URL = 'http://localhost:8000/api/v1';

  // --- API Functions ---
  async function analysePosition(fen: string) {
    setIsLoading(true);
    setAnalysisResult(null);
    setContextInfo(null);
    setVideoList([]);

    try {
      const encodedFen = encodeURIComponent(fen);
      const response = await fetch(`${BACKEND_URL}/analyse/${encodedFen}`);
      const data = await response.json();
      setAnalysisResult(data);

      if (data.source === 'lichess' && data.opening_name) {
        const openingName = data.opening_name.split(':')[0].trim();
        const [contextRes, videoRes] = await Promise.all([
          fetch(`${BACKEND_URL}/context/${encodeURIComponent(openingName)}`),
          fetch(`${BACKEND_URL}/videos/${encodeURIComponent(openingName)}`),
        ]);
        setContextInfo(await contextRes.json());
        setVideoList(await videoRes.json());
      }
    } catch (error) {
      console.error("API Error:", error);
    } finally {
      setIsLoading(false);
    }
  }

  // --- Chessboard Interaction ---
  function onDrop(sourceSquare: string, targetSquare: string): boolean {
    try {
      const gameCopy = new Chess(game.fen());
      gameCopy.move({
        from: sourceSquare,
        to: targetSquare,
        promotion: 'q',
      });
      
      setGame(gameCopy);
      analysePosition(gameCopy.fen());
      return true;

    } catch (error) {
      console.warn("Coup illégal bloqué");
      return false;
    }
  }

  function resetGame() {
    const newGame = new Chess();
    setGame(newGame);
    setAnalysisResult(null);
    setContextInfo(null);
    setVideoList([]);
    setIsLoading(false);
  }

  // --- Rendering ---
  return (
    <div className="main-container">
      <div className="board-container">
        {/* On utilise le composant "AnyChessboard" pour éviter l'erreur de type */}
        <AnyChessboard position={game.fen()} onPieceDrop={onDrop} />
      </div>
      <div className="info-panel">
        <h2>Recommandations de l'agent</h2>
        <button onClick={resetGame}>Réinitialiser</button>

        {isLoading && <p>Analyse en cours...</p>}
        
        {analysisResult && (
          <div id="analysis-result">
            {analysisResult.source === 'lichess' && (
              <>
                <h3>Ouverture : {analysisResult.opening_name}</h3>
                <p>Coups théoriques :</p>
                <ul>
                  {analysisResult.moves.slice(0, 5).map((move: any) => (
                    <li key={move.san}><strong>{move.san}</strong></li>
                  ))}
                </ul>
              </>
            )}
            {analysisResult.source === 'stockfish' && (
              <>
                <h3>Position non théorique</h3>
                <p>Évaluation : <strong>{analysisResult.value_cp / 100}</strong></p>
                <p>Meilleur coup : <strong>{analysisResult.best_move_uci}</strong></p>
              </>
            )}
          </div>
        )}
        
        {contextInfo && !contextInfo.error && (
          <div id="context-info">
            <h4>À propos de cette ouverture</h4>
            <p>{contextInfo.text}</p>
          </div>
        )}

        {videoList && videoList.length > 0 && (
          <div id="video-list">
            <h4>Vidéos explicatives</h4>
            {videoList.slice(0, 3).map((video: any) => (
              <a href={video.url} target="_blank" rel="noopener noreferrer" className="video-link" key={video.video_id}>
                <img src={video.thumbnail} alt={video.title} />
                <p>{video.title}</p>
              </a>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default App;