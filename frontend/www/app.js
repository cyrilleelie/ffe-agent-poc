import { Chessboard, INPUT_EVENT_TYPE } from "https://cdn.jsdelivr.net/npm/cm-chessboard@8.5.0/src/Chessboard.js";
import { Chess } from "https://cdn.jsdelivr.net/npm/chess.js@1.0.0/dist/esm/chess.js";

const BACKEND_URL = "http://localhost:8000/api/v1";

// Récupération des éléments du DOM
const analysisResultEl = document.getElementById("analysis-result");
const contextInfoEl = document.getElementById("context-info");
const videoListEl = document.getElementById("video-list");
const boardContainer = document.querySelector(".board-container");
const infoPanel = document.querySelector(".info-panel");
const resetButton = document.getElementById("reset-button");
const moveFeedbackEl = document.getElementById("move-feedback");
const undoButton = document.getElementById("undo-button");
const redoButton = document.getElementById("redo-button");
const turnIndicatorEl = document.getElementById("turn-indicator");
const videoPlayerContainer = document.getElementById("video-player-container");
const youtubePlayer = document.getElementById("youtube-player");
const closeVideoButton = document.getElementById("close-video-button");

const game = new Chess();
const board = new Chessboard(boardContainer, {
    position: game.fen(),
    style: {
        pieces: { file: "https://cdn.jsdelivr.net/npm/cm-chessboard@8.5.0/assets/pieces/staunty.svg" },
        borderType: "frame"
    }
});

let fenHistory = [game.fen()];
let currentMoveIndex = 0;

// --- FONCTIONS LOGIQUES ---
function undoMove() {
    if (currentMoveIndex > 0) {
        currentMoveIndex--;
        const previousFen = fenHistory[currentMoveIndex];
        game.load(previousFen);
        board.setPosition(previousFen, true);
        analysePosition(previousFen);
        // setMoveFeedback();
        updateButtonStates();
        updateTurnIndicator(previousFen);
    }
}

function redoMove() {
    if (currentMoveIndex < fenHistory.length - 1) {
        currentMoveIndex++;
        const nextFen = fenHistory[currentMoveIndex];
        game.load(nextFen);
        board.setPosition(nextFen, true);
        analysePosition(nextFen);
        // setMoveFeedback();
        updateButtonStates();
        updateTurnIndicator(nextFen);
    }
}

// --- GESTIONNAIRES D'ÉVÉNEMENTS ---
board.enableMoveInput((event) => {
    if (event.type === INPUT_EVENT_TYPE.moveInputFinished) {
        const gameCopy = new Chess(fenHistory[currentMoveIndex]);
        try {
            gameCopy.move({ from: event.squareFrom, to: event.squareTo });
            const newFen = gameCopy.fen();
            fenHistory = fenHistory.slice(0, currentMoveIndex + 1);
            fenHistory.push(newFen);
            currentMoveIndex++;
            game.load(newFen);
            board.setPosition(newFen, true);
            analysePosition(newFen);
            setMoveFeedback();
            updateButtonStates();
            updateTurnIndicator(newFen);
            return true;
        } catch (e) {
            // Logique fonctionnelle pour coups illégaux
            setMoveFeedback("Coup illégal !", "error");
            // Pas besoin d'appeler undoMove ici, le return false suffit
            return false;
        }
    }
    return true; // Accepte les autres événements
});

resetButton.addEventListener('click', () => {
    game.reset();
    fenHistory = [game.fen()];
    currentMoveIndex = 0;
    board.setPosition(game.fen(), true);
    updateButtonStates();
    analysisResultEl.innerHTML = `<p>Jouez un coup pour obtenir une analyse.</p>`;
    contextInfoEl.innerHTML = "";
    videoListEl.innerHTML = "";
    setMoveFeedback();
    updateTurnIndicator(game.fen());
    hideVideoPlayer(); // S'assure que le lecteur est fermé au reset
});

undoButton.addEventListener('click', undoMove);
redoButton.addEventListener('click', redoMove);
closeVideoButton.addEventListener('click', hideVideoPlayer);

// --- FONCTIONS POUR LE LECTEUR VIDÉO ---
function showVideoPlayer(videoId) {
    youtubePlayer.src = `https://www.youtube.com/embed/${videoId}?autoplay=1`;
    videoPlayerContainer.classList.add("visible");
}

function hideVideoPlayer() {
    videoPlayerContainer.classList.remove("visible");
    youtubePlayer.src = ""; // Arrête la vidéo
}

// --- FONCTIONS UTILITAIRES ---
function updateButtonStates() {
    undoButton.disabled = currentMoveIndex === 0;
    redoButton.disabled = currentMoveIndex === fenHistory.length - 1;
}

function setMoveFeedback(message = "", type = "") {
    moveFeedbackEl.innerText = message;
    moveFeedbackEl.className = type;
    if (message !== "") {
        setTimeout(() => setMoveFeedback(), 3000);
    }
}

function updateTurnIndicator(fen) {
    const turn = fen.split(' ')[1];
    turnIndicatorEl.innerText = (turn === 'w') ? "Trait aux Blancs" : "Trait aux Noirs";
}

updateButtonStates();
updateTurnIndicator(game.fen());

// --- LOGIQUE API ---
async function analysePosition(fen) {
    analysisResultEl.innerHTML = `<p>Analyse en cours...</p>`;
    contextInfoEl.innerHTML = "";
    videoListEl.innerHTML = "";
    hideVideoPlayer(); // Cache le lecteur vidéo au début de chaque analyse

    try {
        const encodedFen = encodeURIComponent(fen);
        const analysisResponse = await fetch(`${BACKEND_URL}/analyse/${encodedFen}`);
        if (!analysisResponse.ok) throw new Error(`Analysis API error! status: ${analysisResponse.status}`);
        const analysisData = await analysisResponse.json();
        renderAnalysis(analysisData);

        if (analysisData.source === 'lichess' && analysisData.opening_name && analysisData.opening_name !== "Unknown Opening") {
            const openingNameFromLichess = analysisData.opening_name.split(':')[0].trim();
            const [contextData, videoData] = await Promise.all([
                fetchContext(openingNameFromLichess),
                fetchVideos(openingNameFromLichess) // Utilise le nom Lichess pour fetchVideos
            ]);
            renderContext(contextData);
            // Utilise le nom français (si dispo) pour la recherche vidéo pertinente
            if (contextData && contextData.opening_name) {
                 const frenchNameVideoData = await fetchVideos(contextData.opening_name);
                 renderVideos(frenchNameVideoData);
            } else {
                 renderVideos(videoData); // Fallback sur les vidéos en anglais si pas de nom FR
            }
        }
    } catch (error) {
        console.error("API Error:", error);
        analysisResultEl.innerHTML = `<p>Erreur de communication avec le backend.</p>`;
    }
}

async function fetchContext(openingName) {
    const response = await fetch(`${BACKEND_URL}/context/${encodeURIComponent(openingName)}`);
    return response.json();
}

async function fetchVideos(openingName) {
    const response = await fetch(`${BACKEND_URL}/videos/${encodeURIComponent(openingName)}`);
    return response.json();
}

// --- FONCTIONS D'AFFICHAGE ---
function renderAnalysis(data) {
    let html = "<h3>💡 Analyse</h3>";
    if (data.source === 'lichess') {
        html += `<h4>Ouverture : ${data.opening_name}</h4><p>Coups théoriques :</p><ul>`;
        data.moves.slice(0, 5).forEach(move => {
            html += `<li><strong>${move.san}</strong></li>`;
        });
        html += `</ul>`;
    } else if (data.source === 'stockfish') {
        html += `<h4>Position non théorique</h4>
                 <p>Évaluation : <strong>${data.value_cp / 100}</strong></p>
                 <p>Meilleur coup : <strong>${data.best_move_uci}</strong></p>`;
    }
    analysisResultEl.innerHTML = html;
}

function renderContext(data) {
    if (data && !data.error) {
        contextInfoEl.innerHTML = `<h3>📖 À propos</h3><p>${data.text}</p>`;
        contextInfoEl.style.display = "block";
    } else {
        contextInfoEl.innerHTML = "";
        contextInfoEl.style.display = "none";
    }
}

// Fonction renderVideos avec la logique de clic réintégrée
function renderVideos(data) {
    videoListEl.innerHTML = ""; // Vide la liste précédente
    if (data && data.length > 0) {
        const title = document.createElement("h3");
        title.innerHTML = "🎬 Vidéos";
        videoListEl.appendChild(title);

        data.slice(0, 3).forEach(video => {
            const link = document.createElement("a");
            link.className = "video-link";
            link.href = "#"; // Empêche la navigation par défaut

            // Réattache l'écouteur de clic ici
            link.addEventListener('click', (e) => {
                e.preventDefault(); // Empêche le # d'apparaître dans l'URL
                showVideoPlayer(video.video_id);
            });

            const img = document.createElement("img");
            img.src = video.thumbnail;
            img.alt = video.title;

            const p = document.createElement("p");
            p.innerText = video.title;

            link.appendChild(img);
            link.appendChild(p);
            videoListEl.appendChild(link);
        });
        videoListEl.style.display = "block";
    } else {
        videoListEl.style.display = "none";
    }
}