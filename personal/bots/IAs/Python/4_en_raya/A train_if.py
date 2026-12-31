import argparse
import random
import time

from cuatro_en_raya_ia import Brain, ROWS, COLS, MODEL

DISCOUNT = 0.94
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))


def legal_moves(board):
    return [c for c in range(COLS) if board[0][c] == ""]


def drop(board, col, token):
    for r in range(ROWS - 1, -1, -1):
        if board[r][col] == "":
            board[r][col] = token
            return r
    return None


def undo(board, row, col):
    board[row][col] = ""


def winner(board, token):
    for r in range(ROWS):
        for c in range(COLS):
            if board[r][c] != token:
                continue
            for dr, dc in DIRECTIONS:
                if all(
                    0 <= r + dr * n < ROWS
                    and 0 <= c + dc * n < COLS
                    and board[r + dr * n][c + dc * n] == token
                    for n in range(4)
                ):
                    return True
    return False


def winning_columns(board, token):
    result = []
    for col in legal_moves(board):
        row = drop(board, col, token)
        won = winner(board, token)
        undo(board, row, col)
        if won:
            result.append(col)
    return result


def windows(board):
    """Devuelve todas las líneas posibles de cuatro casillas."""
    result = []
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in DIRECTIONS:
                cells = []
                for n in range(4):
                    rr, cc = r + dr * n, c + dc * n
                    if not (0 <= rr < ROWS and 0 <= cc < COLS):
                        break
                    cells.append(board[rr][cc])
                if len(cells) == 4:
                    result.append(cells)
    return result


def heuristic_score(board):
    """Puntuación sencilla de oportunidades y amenazas en líneas de cuatro."""
    score = 0
    for line in windows(board):
        x_count = line.count("X")
        o_count = line.count("O")
        empty = line.count("")
        if o_count == 0:
            if x_count == 1:
                score += 2
            elif x_count == 2:
                score += 12
            elif x_count == 3:
                score += 90
        if x_count == 0:
            if o_count == 1:
                score -= 2
            elif o_count == 2:
                score -= 14
            elif o_count == 3:
                score -= 110
    # Preferencia moderada por las columnas centrales.
    score += sum(
        (3 - abs(3 - c)) * 0.35
        for c in range(COLS)
        for r in range(ROWS)
        if board[r][c] == "X"
    )
    return score


def if_move(board):
    """Rival IF: gana, bloquea y después elige una jugada heurística segura."""
    # 1. Si puede ganar ahora, gana.
    wins = winning_columns(board, "X")
    if wins:
        return wins[0]

    # 2. Si O puede ganar en su siguiente turno, bloquea esa columna.
    blocks = winning_columns(board, "O")
    if blocks:
        return blocks[0]

    # 3. Evalúa cada jugada. Descarta las que permiten una victoria inmediata de O.
    candidates = []
    for col in legal_moves(board):
        row = drop(board, col, "X")

        if winner(board, "X"):
            undo(board, row, col)
            return col

        opponent_wins = winning_columns(board, "O")
        unsafe = bool(opponent_wins)
        score = heuristic_score(board)

        # 4. Penaliza mucho las jugadas que dejan ganar inmediatamente al rival.
        if unsafe:
            score -= 100000

        undo(board, row, col)
        candidates.append((score, col))

    if not candidates:
        raise RuntimeError("No hay movimientos legales para el rival IF.")

    best_score = max(score for score, _ in candidates)
    best = [col for score, col in candidates if score == best_score]
    return random.choice(best)


def encode(board):
    # La red neuronal siempre juega O: O=+1, X=-1, vacío=0.
    return [
        1.0 if cell == "O" else -1.0 if cell == "X" else 0.0
        for row in board for cell in row
    ]


def neural_move(brain, board, exploration):
    legal = legal_moves(board)
    state = encode(board)
    _, values = brain.forward(state)

    if random.random() < exploration:
        action = random.choice(legal)
    else:
        best = max(values[c] for c in legal)
        action = random.choice([c for c in legal if values[c] == best])

    return state, action


def play_game(brain, exploration):
    board = [[""] * COLS for _ in range(ROWS)]
    history = []

    # IF juega X y empieza; la red neuronal juega O.
    while True:
        col = if_move(board)
        drop(board, col, "X")

        if winner(board, "X"):
            return history, "X"
        if not legal_moves(board):
            return history, None

        state, action = neural_move(brain, board, exploration)
        history.append((state, action))
        drop(board, action, "O")

        if winner(board, "O"):
            return history, "O"
        if not legal_moves(board):
            return history, None


def train_game(brain, history, result):
    reward = 1.0 if result == "O" else -1.0 if result == "X" else 0.0
    count = len(history)

    for position, (state, action) in enumerate(history):
        target = reward * (DISCOUNT ** (count - position - 1))
        for _ in range(30):
            brain.train(state, action, target)


def main():
    parser = argparse.ArgumentParser(
        description="Entrena la IA de cuatro en raya contra un rival basado en reglas IF."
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
    if args.pausa < 0:
        parser.error("--pausa no puede ser negativa")

    brain = Brain()
    loaded = brain.load()

    print("=== TRAIN IF · CUATRO EN RAYA ===")
    print("Cerebro:", "modelo existente cargado" if loaded else "modelo nuevo")
    print("Rival IF: X (empieza)")
    print("Red neuronal: O")
    print("Archivo compartido:", MODEL)
    print("Partidas:", args.partidas)
    print("")

    wins = losses = draws = 0
    started = time.time()

    try:
        for game in range(1, args.partidas + 1):
            history, result = play_game(brain, args.exploracion)
            train_game(brain, history, result)

            if result == "O":
                wins += 1
            elif result == "X":
                losses += 1
            else:
                draws += 1

            if game % args.guardar_cada == 0:
                brain.save()

            if game == 1 or game % 100 == 0 or game == args.partidas:
                elapsed = time.time() - started
                print(
                    f"\rPartidas {game}/{args.partidas} | "
                    f"Victorias IA: {wins} | Derrotas IA: {losses} | "
                    f"Empates: {draws} | {elapsed:.1f}s",
                    end="", flush=True
                )

            if args.pausa:
                time.sleep(args.pausa)

    except KeyboardInterrupt:
        print("\nEntrenamiento interrumpido; guardando...")

    brain.save()
    print("\nCerebro guardado en:", MODEL)
    print(f"Victorias IA: {wins} | Derrotas IA: {losses} | Empates: {draws}")
    print(f"Tiempo total: {time.time() - started:.1f} segundos")
    print("Entrenamiento terminado.")


if __name__ == "__main__":
    main()
