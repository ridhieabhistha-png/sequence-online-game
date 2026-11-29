
import os
import secrets
import string
import threading

from flask import Flask, jsonify, request, send_from_directory
try:
    from .game import create_game, make_move
    except ImportError:
    from game import create_game, make_move
FRONTEND_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend")
)

app = Flask(
    __name__,
    static_folder=FRONTEND_DIR,
    static_url_path="/static"
)

rooms = {}
rooms_lock = threading.Lock()


def generate_room_code():
    characters = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

    while True:
        code = "".join(
            secrets.choice(characters) for _ in range(6)
        )

        if code not in rooms:
            return code


def get_player(room, token):
    for player_id, player_data in room["tokens"].items():
        if secrets.compare_digest(player_data, token):
            return player_id

    return None


def get_game_state(room, player_id, message=""):
    game = room["game"]

    players = {}

    for pid, details in game["players"].items():
        player_info = {
            "name": details["name"],
            "color": details["color"]
        }

        # Only send the requesting player's cards.
        if pid == player_id:
            player_info["hand"] = details["hand"]

        players[pid] = player_info

    return {
        "room_code": room["code"],
        "you_are": player_id,
        "player_count": len(room["tokens"]),
        "players": players,
        "board": game["board"],
        "current_turn": game["current_turn"],
        "game_over": game["game_over"],
        "winner": game["winner"],
        "sequences": game["sequences"],
        "message": message
    }


def authenticate_request():
    code = request.headers.get("X-Room-Code", "").upper()
    token = request.headers.get("X-Player-Token", "")

    room = rooms.get(code)

    if room is None:
        return None, None, None

    player_id = get_player(room, token)

    if player_id is None:
        return None, None, None

    return room, player_id, code


@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/create-room", methods=["POST"])
def create_room():
    with rooms_lock:
        code = generate_room_code()
        token = secrets.token_urlsafe(32)

        room = {
            "code": code,
            "game": create_game(),
            "tokens": {
                "player1": token
            }
        }

        rooms[code] = room

        return jsonify({
            "message": "Room created. Waiting for Player 2.",
            "room_code": code,
            "token": token,
            "state": get_game_state(room, "player1")
        })


@app.route("/join-room", methods=["POST"])
def join_room():
    data = request.get_json(silent=True) or {}

    code = str(data.get("room_code", "")).strip().upper()

    if not code:
        return jsonify({"error": "Enter a room code."}), 400

    with rooms_lock:
        room = rooms.get(code)

        if room is None:
            return jsonify({"error": "Room not found."}), 404

        if "player2" in room["tokens"]:
            return jsonify({"error": "This room is already full."}), 400

        token = secrets.token_urlsafe(32)
        room["tokens"]["player2"] = token

        return jsonify({
            "message": "You joined the game!",
            "room_code": code,
            "token": token,
            "state": get_game_state(room, "player2")
        })


@app.route("/game-state", methods=["GET"])
def game_state():
    room, player_id, code = authenticate_request()

    if room is None:
        return jsonify({"error": "Invalid room or player session."}), 401

    with rooms_lock:
        return jsonify(get_game_state(room, player_id))


@app.route("/move", methods=["POST"])
def move():
    room, player_id, code = authenticate_request()

    if room is None:
        return jsonify({"error": "Invalid room or player session."}), 401

    data = request.get_json(silent=True) or {}

    try:
        card_index = int(data["card_index"])
        row = int(data["row"])
        col = int(data["col"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Invalid move data."}), 400

    with rooms_lock:
        success, message = make_move(
            room["game"],
            player_id,
            card_index,
            row,
            col
        )

        if not success:
            return jsonify({"error": message}), 400

        return jsonify(
            get_game_state(room, player_id, message)
        )


if __name__ == "__main__":
    app.run(debug=True)
