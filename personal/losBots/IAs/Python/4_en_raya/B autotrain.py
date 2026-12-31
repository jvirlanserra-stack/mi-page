import argparse
import random
import time

from cuatro_en_raya_ia import Brain, ROWS, COLS, MODEL


def legal_moves(board):
    return [c for c in range(COLS) if board[0][c] == ""]


def drop(board, col, token):
    for r in range(ROWS - 1, -1, -1):
        if board[r][col] == "":
            board[r][col] = token
            return


def winner(board, token):
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c] != token:
                continue
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                if all(
                    0 <= r + dr * n < ROWS
                    and 0 <= c + dc * n < COLS
                    and board[r + dr * n][c + dc * n] == token
                    for n in range(4)
                ):
                    return True
    return False


def encode(board, player):
    opponent = "O" if player == "X" else "X"
    return [
        1.0 if cell == player else -1.0 if cell == opponent else 0.0
        for row in board for cell in row
    ]


def play_game(brain, epsilon):
    board = [[""] * COLS for _ in range(ROWS)]
    histories = {"X": [], "O": []}
    player = "X"

    while True:
        legal = legal_moves(board)
        state = encode(board, player)
        _, values = brain.forward(state)

        if random.random() < epsilon:
            action = random.choice(legal)
        else:
            action = max(legal, key=lambda c: values[c])

        histories[player].append((state, action))
        drop(board, action, player)

        if winner(board, player):
            return histories, player
        if not legal_moves(board):
            return histories, None

        player = "O" if player == "X" else "X"


def train_game(brain, histories, winner_token):
    for player in ("X", "O"):
        reward = 0.0 if winner_token is None else (1.0 if winner_token == player else -1.0)
        moves = histories[player]
        count = len(moves)

        for pos, (state, action) in enumerate(moves):
            target = reward * (0.94 ** (count - pos - 1))
            for _ in range(30):
                brain.train(state, action, target)


def main():
    parser = argparse.ArgumentParser(
        description="Entrena la IA de cuatro en raya jugando contra sí misma."
    )
    parser.add_argument("--partidas", type=int, default=10000)
    parser.add_argument("--exploracion", type=float, default=0.15)
    parser.add_argument("--guardar-cada", type=int, default=100)
    parser.add_argument("--pausa", type=float, default=0.0,
                        help="Pausa en segundos entre partidas.")
    args = parser.parse_args()

    if args.partidas < 1:
        parser.error("--partidas debe ser al menos 1")
    if not 0 <= args.exploracion <= 1:
        parser.error("--exploracion debe estar entre 0 y 1")
    if args.guardar_cada < 1:
        parser.error("--guardar-cada debe ser al menos 1")

    brain = Brain()
    loaded = brain.load()
    print("Cerebro cargado." if loaded else "No había cerebro guardado: empieza uno nuevo.")
    print(f"Entrenando {args.partidas} partidas. Archivo: {MODEL}")
    print("Cierra la interfaz gráfica mientras se ejecuta este entrenamiento.\n")

    wins = {"X": 0, "O": 0, "draw": 0}
    started = time.time()

    try:
        for game in range(1, args.partidas + 1):
            histories, winner_token = play_game(brain, args.exploracion)
            train_game(brain, histories, winner_token)

            if winner_token is None:
                wins["draw"] += 1
            else:
                wins[winner_token] += 1

            if game % args.guardar_cada == 0:
                brain.save()

            if game == 1 or game % 100 == 0 or game == args.partidas:
                elapsed = time.time() - started
                print(
                    f"\rPartidas {game}/{args.partidas} | "
                    f"X: {wins['X']} | O: {wins['O']} | "
                    f"Empates: {wins['draw']} | {elapsed:.1f}s",
                    end="", flush=True
                )

            if args.pausa > 0:
                time.sleep(args.pausa)

    except KeyboardInterrupt:
        print("\nEntrenamiento interrumpido; guardando...")

    brain.save()
    print(f"\nCerebro guardado en: {MODEL}")
    print("Entrenamiento terminado.")


if __name__ == "__main__":
    main()
