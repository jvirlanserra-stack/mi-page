"""
autotrain.py
Entrena la misma red neuronal de tres_en_raya_ia.py mediante autojuego.

Uso:
    python autotrain.py
    python autotrain.py --partidas 10000
    python autotrain.py --partidas 50000 --exploracion 0.20

Los dos programas comparten neuronas_tres_en_raya.json.
"""

import argparse
import random
import time

from tres_en_raya_ia import NeuralNetwork, MODEL_FILE, LEARNING_RATE

LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6)
)

DISCOUNT = 0.92


def winner(board):
    for a, b, c in LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return None


def encode(board, player):
    """Codifica el tablero desde el punto de vista del jugador que mueve."""
    return [
        1.0 if cell == player else -1.0 if cell else 0.0
        for cell in board
    ]


def choose_move(net, board, player, exploration):
    legal = [i for i, cell in enumerate(board) if not cell]
    state = encode(board, player)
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
    player = "X"

    while True:
        state, action = choose_move(net, board, player, exploration)
        history.append((state, action, player))
        board[action] = player

        result = winner(board)
        if result:
            final_result = result
            break

        if all(board):
            final_result = None
            break

        player = "O" if player == "X" else "X"

    # Cada movimiento recibe una recompensa desde la perspectiva
    # del jugador que lo realizó: ganar +1, perder -1, empate 0.
    total = len(history)
    for position, (state, action, player) in enumerate(history):
        if final_result is None:
            reward = 0.0
        elif final_result == player:
            reward = 1.0
        else:
            reward = -1.0

        target = reward * (DISCOUNT ** (total - position - 1))

        # Varias actualizaciones sobre la decisión tomada.
        for _ in range(8):
            net.train_one(state, action, target)

    return final_result


def main():
    # VALORES PREDETERMINADOS
    DEFAULT_PARTIDAS = 10000
    DEFAULT_EXPLORACION = 0.20
    DEFAULT_GUARDAR_CADA = 500

    parser = argparse.ArgumentParser()
    parser.add_argument("--partidas", type=int)
    parser.add_argument("--exploracion", type=float)
    parser.add_argument("--guardar-cada", type=int)

    args = parser.parse_args()

    # PARTIDAS
    partidas = args.partidas

    if partidas is None or partidas < 1:
        try:
            partidas = int(input(
                f"Partidas [{DEFAULT_PARTIDAS}]: "
            ))
            if partidas < 1:
                partidas = DEFAULT_PARTIDAS
        except ValueError:
            partidas = DEFAULT_PARTIDAS
        except EOFError:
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
        except ValueError:
            exploracion = DEFAULT_EXPLORACION
        except EOFError:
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
        except ValueError:
            guardar_cada = DEFAULT_GUARDAR_CADA
        except EOFError:
            guardar_cada = DEFAULT_GUARDAR_CADA

    net = NeuralNetwork()
    loaded = net.load()

    print("=== AUTOTRAIN · TRES EN RAYA ===")
    print("Cerebro:", "modelo existente cargado" if loaded else "modelo nuevo")
    print("Archivo compartido:", MODEL_FILE)
    print("Partidas:", partidas)
    print("Exploración:", exploracion)
    print("Guardar cada:", guardar_cada)

    wins_x = wins_o = draws = 0
    start = time.time()

    for game in range(1, partidas + 1):
        result = train_game(net, exploracion)

        if result == "X":
            wins_x += 1
        elif result == "O":
            wins_o += 1
        else:
            draws += 1

        if game % guardar_cada == 0:
            net.save()

        if game % 100 == 0 or game == partidas:
            elapsed = time.time() - start
            print(
                f"\rPartidas {game}/{partidas} | "
                f"X: {wins_x} | O: {wins_o} | Empates: {draws} | "
                f"{elapsed:.1f}s",
                end="",
                flush=True
            )

    net.save()

    print("\n\nEntrenamiento terminado.")
    print(f"X: {wins_x} | O: {wins_o} | Empates: {draws}")
    print(f"Tiempo: {time.time() - start:.1f} segundos")
    print("Cerebro guardado:", MODEL_FILE)


if __name__ == "__main__":
    main()
