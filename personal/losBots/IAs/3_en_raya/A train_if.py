"""
train_if.py
Entrena la red neuronal de tres_en_raya_ia.py contra un rival basado en reglas IF.

La red neuronal juega siempre con O, igual que en tres_en_raya_ia.py.
El rival IF juega con X y empieza cada partida.

Uso:
    python train_if.py
    python train_if.py --partidas 20000
    python train_if.py --partidas 20000 --exploracion 0.15

Comparte neuronas_tres_en_raya.json con tres_en_raya_ia.py y autotrain.py.
"""

import argparse
import random
import time

from tres_en_raya_ia import NeuralNetwork, MODEL_FILE

LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6)
)
CORNERS = (0, 2, 6, 8)
SIDES = (1, 3, 5, 7)

DISCOUNT = 0.92


def winner(board):
    for a, b, c in LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return None


def winning_move(board, player):
    for i, cell in enumerate(board):
        if not cell:
            board[i] = player
            won = winner(board) == player
            board[i] = ""
            if won:
                return i
    return None


def fork_moves(board, player):
    """Casillas que crean dos amenazas de victoria simultáneas."""
    result = []
    for i, cell in enumerate(board):
        if cell:
            continue
        board[i] = player
        threats = 0
        for j, other in enumerate(board):
            if other:
                continue
            board[j] = player
            if winner(board) == player:
                threats += 1
            board[j] = ""
        board[i] = ""
        if threats >= 2:
            result.append(i)
    return result


def if_move(board):
    """
    Rival basado en prioridades IF:
    1. Ganar si puede.
    2. Bloquear una victoria inmediata.
    3. Crear una bifurcación.
    4. Evitar bifurcaciones rivales.
    5. Centro, esquina opuesta, esquina y lado.
    """
    move = winning_move(board, "X")
    if move is not None:
        return move

    move = winning_move(board, "O")
    if move is not None:
        return move

    forks = fork_moves(board, "X")
    if forks:
        return forks[0]

    opponent_forks = fork_moves(board, "O")
    if len(opponent_forks) == 1:
        return opponent_forks[0]
    if len(opponent_forks) > 1:
        # Intenta crear una amenaza inmediata que obligue a responder.
        for i, cell in enumerate(board):
            if not cell:
                board[i] = "X"
                creates_win = winning_move(board, "X") is not None
                board[i] = ""
                if creates_win:
                    return i
        return opponent_forks[0]

    if not board[4]:
        return 4

    opposite = {0: 8, 2: 6, 6: 2, 8: 0}
    for corner, other in opposite.items():
        if board[corner] == "O" and not board[other]:
            return other

    for i in CORNERS:
        if not board[i]:
            return i

    for i in SIDES:
        if not board[i]:
            return i

    return next(i for i, cell in enumerate(board) if not cell)


def encode(board):
    # La red neuronal siempre es O: O=+1, X=-1, vacío=0.
    return [
        1.0 if cell == "O" else -1.0 if cell == "X" else 0.0
        for cell in board
    ]


def neural_move(net, board, exploration):
    legal = [i for i, cell in enumerate(board) if not cell]
    state = encode(board)
    values = net.values(state)

    if random.random() < exploration:
        action = random.choice(legal)
    else:
        best = max(values[i] for i in legal)
        candidates = [i for i in legal if values[i] == best]
        action = random.choice(candidates)

    return state, action


def train_game(net, exploration):
    board = [""] * 9
    history = []

    # IF juega X y comienza.
    while True:
        board[if_move(board)] = "X"
        result = winner(board)
        if result:
            final_result = result
            break
        if all(board):
            final_result = None
            break

        state, action = neural_move(net, board, exploration)
        history.append((state, action))
        board[action] = "O"

        result = winner(board)
        if result:
            final_result = result
            break
        if all(board):
            final_result = None
            break

    # Recompensa para la red: ganar +1, perder -1, empate 0.
    reward = 1.0 if final_result == "O" else -1.0 if final_result == "X" else 0.0
    count = len(history)

    for position, (state, action) in enumerate(history):
        target = reward * (DISCOUNT ** (count - position - 1))
        for _ in range(35):
            net.train_one(state, action, target)

    return final_result


def main():
    # VALORES PREDETERMINADOS
    DEFAULT_PARTIDAS = 10000
    DEFAULT_EXPLORACION = 0.15
    DEFAULT_GUARDAR_CADA = 250

    parser = argparse.ArgumentParser()
    parser.add_argument("--partidas", type=int)
    parser.add_argument("--exploracion", type=float)
    parser.add_argument("--guardar-cada", type=int)

    args = parser.parse_args()

    # PARTIDAS
    partidas = args.partidas

    if partidas is None or partidas < 1:
        try:
            partidas = int(input(f"Partidas [{DEFAULT_PARTIDAS}]: "))
            if partidas < 1:
                partidas = DEFAULT_PARTIDAS
        except (ValueError, EOFError):
            partidas = DEFAULT_PARTIDAS

    # EXPLORACIÓN
    exploracion = args.exploracion

    if exploracion is None or not 0 <= exploracion <= 1:
        try:
            exploracion = float(input(
                f"Exploración [{DEFAULT_EXPLORACION}]: "
            ))
            if not 0 <= exploracion <= 1:
                exploracion = DEFAULT_EXPLORACION
        except (ValueError, EOFError):
            exploracion = DEFAULT_EXPLORACION

    # GUARDAR CADA
    guardar_cada = args.guardar_cada

    if guardar_cada is None or guardar_cada < 1:
        try:
            guardar_cada = int(input(
                f"Guardar cada [{DEFAULT_GUARDAR_CADA}]: "
            ))
            if guardar_cada < 1:
                guardar_cada = DEFAULT_GUARDAR_CADA
        except (ValueError, EOFError):
            guardar_cada = DEFAULT_GUARDAR_CADA

    net = NeuralNetwork()
    loaded = net.load()

    print("=== TRAIN IF · TRES EN RAYA ===")
    print("Cerebro:", "modelo existente cargado" if loaded else "modelo nuevo")
    print("Rival: IF (X)")
    print("Red neuronal: O")
    print("Archivo compartido:", MODEL_FILE)
    print("Partidas:", partidas)
    print("Exploración:", exploracion)
    print("Guardar cada:", guardar_cada)

    wins = losses = draws = 0
    start = time.time()

    for game in range(1, partidas + 1):
        result = train_game(net, exploracion)

        if result == "O":
            wins += 1
        elif result == "X":
            losses += 1
        else:
            draws += 1

        if game % guardar_cada == 0:
            net.save()

        if game % 100 == 0 or game == partidas:
            elapsed = time.time() - start
            print(
                f"\rPartidas {game}/{partidas} | "
                f"Victorias IA: {wins} | Derrotas IA: {losses} | "
                f"Empates: {draws} | {elapsed:.1f}s",
                end="",
                flush=True
            )

    net.save()

    print("\n\nEntrenamiento terminado.")
    print(f"Victorias IA: {wins} | Derrotas IA: {losses} | Empates: {draws}")
    print(f"Tiempo total: {time.time() - start:.1f} segundos")
    print("Cerebro guardado:", MODEL_FILE)


if __name__ == "__main__":
    main()
