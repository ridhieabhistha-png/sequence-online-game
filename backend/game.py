
import random

SUITS = ["Hearts", "Diamonds", "Clubs", "Spades"]

RANKS = [
    "A", "2", "3", "4", "5", "6", "7",
    "8", "9", "10", "J", "Q", "K"
]

TWO_EYED_JACKS = ["Clubs", "Diamonds"]
ONE_EYED_JACKS = ["Hearts", "Spades"]


# --------------------------------------------------
# 1. CREATE AND SHUFFLE DECK
# --------------------------------------------------

def create_deck():
    deck = []

    for _ in range(2):
        for suit in SUITS:
            for rank in RANKS:
                deck.append({
                    "rank": rank,
                    "suit": suit
                })

    random.shuffle(deck)
    return deck


# --------------------------------------------------
# 2. DEAL CARDS
# --------------------------------------------------

def deal_cards(deck):
    player_one = []
    player_two = []

    for _ in range(7):
        player_one.append(deck.pop())
        player_two.append(deck.pop())

    return player_one, player_two


# --------------------------------------------------
# 3. TRADITIONAL SEQUENCE BOARD
# --------------------------------------------------

def create_board():

    layout = [
        ["FREE", "6D", "7D", "8D", "9D", "10D", "QD", "KD", "AD", "FREE"],
        ["5D", "3H", "2H", "2S", "3S", "4S", "5S", "6S", "7S", "AC"],
        ["4D", "4H", "KD", "AD", "AC", "KC", "QC", "10C", "8S", "KC"],
        ["3D", "5H", "QD", "QH", "10H", "9H", "8H", "9C", "9S", "QC"],
        ["2D", "6H", "10D", "KH", "3H", "2H", "7H", "8C", "10S", "10C"],
        ["AS", "7H", "9D", "AH", "4H", "5H", "6H", "7C", "QS", "9C"],
        ["KS", "8H", "8D", "2C", "3C", "4C", "5C", "6C", "KS", "8C"],
        ["QS", "9H", "7D", "6D", "5D", "4D", "3D", "2D", "AS", "7C"],
        ["10S", "10H", "QH", "KH", "AH", "2C", "3C", "4C", "5C", "6C"],
        ["FREE", "9S", "8S", "7S", "6S", "5S", "4S", "3S", "2S", "FREE"]
    ]

    suit_names = {
        "D": "Diamonds",
        "H": "Hearts",
        "C": "Clubs",
        "S": "Spades"
    }

    board = []

    for row in layout:
        board_row = []

        for code in row:

            if code == "FREE":
                board_row.append({
                    "rank": None,
                    "suit": None,
                    "free": True,
                    "chip": None
                })

            else:

                if code.startswith("10"):
                    rank = "10"
                    suit_code = code[2:]
                else:
                    rank = code[0]
                    suit_code = code[1:]

                board_row.append({
                    "rank": rank,
                    "suit": suit_names[suit_code],
                    "free": False,
                    "chip": None
                })

        board.append(board_row)

    return board


# --------------------------------------------------
# 4. CREATE NEW GAME
# --------------------------------------------------

def create_game():

    deck = create_deck()

    player_one, player_two = deal_cards(deck)

    return {
        "board": create_board(),

        "players": {
            "player1": {
                "name": "Player 1",
                "color": "blue",
                "hand": player_one
            },

            "player2": {
                "name": "Player 2",
                "color": "green",
                "hand": player_two
            }
        },

        "current_turn": "player1",
        "deck": deck,
        "game_over": False,
        "winner": None,

        "sequences": {
            "player1": [],
            "player2": []
        }
    }


# --------------------------------------------------
# 5. FIND ALL POSSIBLE FIVE-CHIP SEQUENCES
# --------------------------------------------------

def find_sequences(board, color):

    sequences = []

    directions = [
        (0, 1),    # Horizontal
        (1, 0),    # Vertical
        (1, 1),    # Diagonal
        (1, -1)    # Reverse diagonal
    ]

    for row in range(10):
        for col in range(10):

            for dr, dc in directions:

                positions = []

                for step in range(5):

                    r = row + dr * step
                    c = col + dc * step

                    if not (0 <= r < 10 and 0 <= c < 10):
                        break

                    cell = board[r][c]

                    if cell["chip"] == color or cell["free"]:
                        positions.append((r, c))
                    else:
                        break

                if len(positions) == 5:

                    if positions not in sequences:
                        sequences.append(positions)

    return sequences


# --------------------------------------------------
# 6. SELECT VALID COMPLETED SEQUENCES
# --------------------------------------------------

def select_completed_sequences(candidates):

    # Two sequences may share one position,
    # but cannot share more than one position.

    for i in range(len(candidates)):

        for j in range(i + 1, len(candidates)):

            first = set(candidates[i])
            second = set(candidates[j])

            shared_positions = first.intersection(second)

            if len(shared_positions) <= 1:

                return [
                    candidates[i],
                    candidates[j]
                ]

    # If there is no valid pair, protect one sequence.

    if candidates:
        return [candidates[0]]

    return []


# --------------------------------------------------
# 7. CHECK WINNER
# --------------------------------------------------

def check_winner(game):

    for player, details in game["players"].items():

        candidates = find_sequences(
            game["board"],
            details["color"]
        )

        completed = select_completed_sequences(candidates)

        game["sequences"][player] = completed

        if len(completed) >= 2:

            game["game_over"] = True
            game["winner"] = player

            return player

    return None


# --------------------------------------------------
# 8. CHECK WHETHER A CHIP IS PROTECTED
# --------------------------------------------------

def is_protected(game, row, col):

    for player_sequences in game["sequences"].values():

        for sequence in player_sequences:

            if (row, col) in sequence:
                return True

    return False


# --------------------------------------------------
# 9. PLAY A MOVE
# --------------------------------------------------

def make_move(game, player, card_index, row, col):

    if game["game_over"]:
        return False, "The game is over."

    if player not in game["players"]:
        return False, "Invalid player."

    if player != game["current_turn"]:
        return False, "It is not your turn."

    if not (0 <= row < 10 and 0 <= col < 10):
        return False, "Invalid board position."

    hand = game["players"][player]["hand"]

    if not (0 <= card_index < len(hand)):
        return False, "Invalid card selection."

    card = hand[card_index]
    position = game["board"][row][col]

    if position["free"]:
        return False, "This is a free corner."

    color = game["players"][player]["color"]

    opponent_color = (
        "green" if color == "blue" else "blue"
    )

    # TWO-EYED JACK: PLACE A CHIP ANYWHERE EMPTY

    if card["rank"] == "J" and card["suit"] in TWO_EYED_JACKS:

        if position["chip"] is not None:
            return False, "This position is already occupied."

        position["chip"] = color

    # ONE-EYED JACK: REMOVE OPPONENT CHIP

    elif card["rank"] == "J" and card["suit"] in ONE_EYED_JACKS:

        if position["chip"] != opponent_color:
            return False, "Choose an opponent's chip."

        if is_protected(game, row, col):
            return False, "You cannot remove a chip in a completed Sequence."

        position["chip"] = None

    # NORMAL CARD

    else:

        if (
            position["rank"] != card["rank"]
            or position["suit"] != card["suit"]
        ):
            return False, "That card does not match this board position."

        if position["chip"] is not None:
            return False, "This position is already occupied."

        position["chip"] = color

    # REMOVE PLAYED CARD

    hand.pop(card_index)

    # DRAW REPLACEMENT CARD

    if game["deck"]:
        hand.append(game["deck"].pop())

    # CHECK FOR WINNER

    winner = check_winner(game)

    if winner:
        return True, f"{game['players'][winner]['name']} wins!"

    # CHANGE TURN

    game["current_turn"] = (
        "player2" if player == "player1" else "player1"
    )

    return True, "Move successful."
