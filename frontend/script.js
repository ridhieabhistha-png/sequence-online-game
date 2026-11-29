
let game = null;
let selectedCard = null;

let roomCode = null;
let playerToken = null;
let myPlayer = null;

let pollingInterval = null;

const suits = {
    Hearts: "♥",
    Diamonds: "♦",
    Clubs: "♣",
    Spades: "♠"
};

function getSuitColor(suit) {
    return ["Hearts", "Diamonds"].includes(suit)
        ? "red"
        : "black";
}

function getFaceDesign(rank, suit) {
    if (rank === "J") {
        if (["Clubs", "Diamonds"].includes(suit)) {
            return {
                symbol: "◎ ◎",
                title: "TWO-EYED JACK",
                subtitle: "WILD CARD",
                type: "two-eyed"
            };
        }

        return {
            symbol: "◎",
            title: "ONE-EYED JACK",
            subtitle: "REMOVE CHIP",
            type: "one-eyed"
        };
    }

    const designs = {
        Q: {
            symbol: "♛",
            title: "QUEEN",
            subtitle: "ROYAL CARD",
            type: "queen"
        },
        K: {
            symbol: "♚",
            title: "KING",
            subtitle: "ROYAL CARD",
            type: "king"
        }
    };

    return designs[rank] || null;
}


// =====================================
// LOBBY
// =====================================

function showLobbyMessage(message) {
    document.getElementById("lobby-message").textContent = message;
}

async function createRoom() {
    try {
        showLobbyMessage("Creating your room...");

        const response = await fetch("/create-room", {
            method: "POST"
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not create room.");
        }

        roomCode = result.room_code;
        playerToken = result.token;
        myPlayer = "player1";

        sessionStorage.setItem("sequence_room", roomCode);
        sessionStorage.setItem("sequence_token", playerToken);
        sessionStorage.setItem("sequence_player", myPlayer);

        game = result.state;

    

        enterGame();
    } catch (error) {
        showLobbyMessage(error.message);
    }
}


async function joinRoom() {
    const code = document
        .getElementById("room-code-input")
        .value.trim()
        .toUpperCase();

    if (code.length !== 6) {
        showLobbyMessage("Enter a valid six-character room code.");
        return;
    }

    try {
        showLobbyMessage("Joining room...");

        const response = await fetch("/join-room", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                room_code: code
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not join room.");
        }

        roomCode = result.room_code;
        playerToken = result.token;
        myPlayer = "player2";

        sessionStorage.setItem("sequence_room", roomCode);
        sessionStorage.setItem("sequence_token", playerToken);
        sessionStorage.setItem("sequence_player", myPlayer);

        game = result.state;

        enterGame();
    } catch (error) {
        showLobbyMessage(error.message);
    }
}


function enterGame() {
    document.getElementById("lobby").style.display = "none";
    document.getElementById("game-area").style.display = "block";

    document.getElementById("room-display").textContent =
        "ROOM CODE: " + roomCode;

    selectedCard = null;

    renderGame();

    if (pollingInterval) {
        clearInterval(pollingInterval);
    }

    pollingInterval = setInterval(refreshGame, 1500);
}


// =====================================
// SERVER COMMUNICATION
// =====================================

function getHeaders() {
    return {
        "Content-Type": "application/json",
        "X-Room-Code": roomCode,
        "X-Player-Token": playerToken
    };
}


async function refreshGame() {
    if (!roomCode || !playerToken) {
        return;
    }

    try {
        const response = await fetch("/game-state", {
            method: "GET",
            headers: getHeaders()
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Connection lost.");
        }

        game = result;
        renderGame();

    } catch (error) {
        document.getElementById("opponent-status").textContent =
            "Connection interrupted. Reconnecting...";
    }
}


// =====================================
// RENDER GAME
// =====================================

function renderGame() {
    if (!game) return;

    renderBoard();
    renderHands();
    renderStatus();
}


function renderStatus() {
    const turnElement = document.getElementById("turn");
    const statusElement = document.getElementById("opponent-status");

    const opponentJoined = game.player_count === 2;

    if (!opponentJoined) {
        turnElement.textContent = "Waiting for Player Two...";
        statusElement.textContent =
            "Share your room code with your opponent.";
        return;
    }

    statusElement.textContent = "Both players are connected.";

    if (game.game_over) {
        const winnerName =
            game.players[game.winner]?.name || "A player";

        turnElement.textContent = winnerName + " wins!";
        return;
    }

    if (game.current_turn === myPlayer) {
        turnElement.textContent = "Your Turn";
    } else {
        turnElement.textContent = "Opponent's Turn";
    }
}


// =====================================
// PLAYING CARDS
// =====================================

function createCardButton(card, index) {
    const button = document.createElement("button");

    const color = getSuitColor(card.suit);
    const symbol = suits[card.suit];
    const face = getFaceDesign(card.rank, card.suit);

    button.className = "playing-card";

    if (selectedCard === index) {
        button.classList.add("selected");
    }

    let centerContent;

    if (face) {
        centerContent = `
            <div class="face-art ${color} ${face.type}">
                <span class="face-decoration">✦</span>
                <span class="face-symbol">${face.symbol}</span>
                <span class="face-title">${face.title}</span>
                <span class="face-subtitle">${face.subtitle}</span>
                <span class="face-decoration">✦</span>
            </div>
        `;
    } else {
        centerContent = `
            <div class="card-center ${color}">
                ${symbol}
            </div>
        `;
    }

    button.innerHTML = `
        <div class="card-top ${color}">
            <span class="card-rank">${card.rank}</span>
            <span class="card-suit">${symbol}</span>
        </div>

        ${centerContent}

        <div class="card-bottom ${color}">
            <span class="card-rank">${card.rank}</span>
            <span class="card-suit">${symbol}</span>
        </div>
    `;

    button.addEventListener("click", () => {
        if (game.current_turn !== myPlayer) {
            alert("It is not your turn!");
            return;
        }

        if (game.player_count < 2) {
            alert("Wait for Player Two to join.");
            return;
        }

        selectedCard = index;
        renderHands();
    });

    return button;
}


function renderHands() {
    const player1Hand = document.getElementById("player1-hand");
    const player2Hand = document.getElementById("player2-hand");

    player1Hand.innerHTML = "";
    player2Hand.innerHTML = "";

    const myHand = game.players[myPlayer]?.hand || [];

    const myHandElement =
        myPlayer === "player1" ? player1Hand : player2Hand;

    const opponentHandElement =
        myPlayer === "player1" ? player2Hand : player1Hand;

    myHand.forEach((card, index) => {
        myHandElement.appendChild(
            createCardButton(card, index)
        );
    });

    opponentHandElement.innerHTML = `
        <p class="opponent-hand-message">
            ${game.player_count === 2
                ? "Your opponent's cards are hidden."
                : "Waiting for opponent..."}
        </p>
    `;

    document.getElementById("player1-panel")
        .classList.toggle("my-panel", myPlayer === "player1");

    document.getElementById("player2-panel")
        .classList.toggle("my-panel", myPlayer === "player2");
}


// =====================================
// BOARD
// =====================================

function renderBoard() {
    const boardElement = document.getElementById("board");

    boardElement.innerHTML = "";

    game.board.forEach((row, rowIndex) => {
        row.forEach((cell, colIndex) => {
            const square = document.createElement("button");

            square.className = "square";

            if (cell.free) {
                square.textContent = "✦";
                square.classList.add("free");
            } else {
                square.textContent =
                    `${cell.rank}${suits[cell.suit]}`;
            }

            if (cell.chip) {
                const chip = document.createElement("span");

                chip.className =
                    `chip-token ${cell.chip}-chip`;

                square.appendChild(chip);
            }

            square.addEventListener("click", () => {
                playMove(rowIndex, colIndex);
            });

            boardElement.appendChild(square);
        });
    });
}


// =====================================
// PLAY MOVE
// =====================================

async function playMove(row, col) {
    if (selectedCard === null) {
        alert("Select a card first!");
        return;
    }

    if (game.player_count < 2) {
        alert("Wait for Player Two to join.");
        return;
    }

    if (game.current_turn !== myPlayer) {
        alert("It is not your turn!");
        return;
    }

    try {
        const response = await fetch("/move", {
            method: "POST",
            headers: getHeaders(),
            body: JSON.stringify({
                card_index: selectedCard,
                row: row,
                col: col
            })
        });

        const result = await response.json();

        if (!response.ok) {
            alert(result.error || "Invalid move.");
            return;
        }

        game = result;
        selectedCard = null;

        renderGame();

        if (game.game_over) {
            alert(result.message);
        }

    } catch (error) {
        alert("Could not complete your move.");
    }
}


// =====================================
// LEAVE ROOM
// =====================================

function leaveRoom() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
    sessionStorage.removeItem("sequence_room");
    sessionStorage.removeItem("sequence_token");
    sessionStorage.removeItem("sequence_player");

    game = null;
    selectedCard = null;
    roomCode = null;
    playerToken = null;
    myPlayer = null;

    document.getElementById("game-area").style.display = "none";
    document.getElementById("lobby").style.display = "block";

    document.getElementById("room-code-input").value = "";

    showLobbyMessage("");
}


// =====================================
// EVENT LISTENERS
// =====================================

document.getElementById("create-room")
    .addEventListener("click", createRoom);

document.getElementById("join-room")
    .addEventListener("click", joinRoom);

document.getElementById("leave-room")
    .addEventListener("click", leaveRoom);


    // COPY ROOM CODE

document.getElementById("copy-room-code")
    .addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(roomCode);

            const button = document.getElementById("copy-room-code");
            button.textContent = "COPIED!";

            setTimeout(() => {
                button.textContent = "COPY CODE";
            }, 1500);

        } catch (error) {
            alert("Could not copy the room code. Please copy it manually.");
        }
    });


// RESTORE GAME AFTER REFRESH

async function restoreSession() {
    const savedRoom = sessionStorage.getItem("sequence_room");
    const savedToken = sessionStorage.getItem("sequence_token");
    const savedPlayer = sessionStorage.getItem("sequence_player");

    if (!savedRoom || !savedToken || !savedPlayer) {
        return;
    }

    roomCode = savedRoom;
    playerToken = savedToken;
    myPlayer = savedPlayer;

    try {
        const response = await fetch("/game-state", {
            headers: getHeaders()
        });

        if (!response.ok) {
            throw new Error("Session expired.");
        }

        game = await response.json();
        enterGame();

    } catch (error) {
        leaveRoom();
        showLobbyMessage("Your previous game session could not be restored.");
    }
}

restoreSession();