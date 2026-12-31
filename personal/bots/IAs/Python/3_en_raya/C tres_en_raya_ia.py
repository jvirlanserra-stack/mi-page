import ialab
import tkinter as tk
from tkinter import messagebox
import json
import math
import random

# Tres en raya con una pequeña red neuronal (9 -> 32 -> 9).
# Aprende únicamente de las partidas jugadas contra una persona.
# Sus pesos se guardan en neuronas_tres_en_raya.json.

BASE_DIR = ialab.path.dirname(ialab.path.abspath(__file__))
MODEL_FILE = ialab.path.join(BASE_DIR, "neuronas_tres_en_raya.json")

INPUTS = 9
HIDDEN = 32
OUTPUTS = 9
LEARNING_RATE = 0.025
DISCOUNT = 0.92


def sigmoid(x):
    x = max(-30.0, min(30.0, x))
    return 1.0 / (1.0 + math.exp(-x))


class NeuralNetwork:
    def __init__(self):
        self.w1 = [[random.uniform(-0.25, 0.25) for _ in range(INPUTS)]
                   for _ in range(HIDDEN)]
        self.b1 = [random.uniform(-0.1, 0.1) for _ in range(HIDDEN)]
        self.w2 = [[random.uniform(-0.25, 0.25) for _ in range(HIDDEN)]
                   for _ in range(OUTPUTS)]
        self.b2 = [random.uniform(-0.1, 0.1) for _ in range(OUTPUTS)]

    def forward(self, state):
        hidden = []
        for j in range(HIDDEN):
            total = self.b1[j]
            for i in range(INPUTS):
                total += self.w1[j][i] * state[i]
            hidden.append(math.tanh(total))

        output = []
        for k in range(OUTPUTS):
            total = self.b2[k]
            for j in range(HIDDEN):
                total += self.w2[k][j] * hidden[j]
            output.append(total)
        return hidden, output

    def values(self, state):
        return self.forward(state)[1]

    def train_one(self, state, action, target):
        hidden, output = self.forward(state)
        error = output[action] - target

        # Retropropagación: solo se entrena la salida de la acción elegida.
        grad_out = 2.0 * error
        old_weights = self.w2[action][:]

        for j in range(HIDDEN):
            self.w2[action][j] -= LEARNING_RATE * grad_out * hidden[j]
        self.b2[action] -= LEARNING_RATE * grad_out

        for j in range(HIDDEN):
            grad_hidden = grad_out * old_weights[j] * (1.0 - hidden[j] ** 2)
            for i in range(INPUTS):
                self.w1[j][i] -= LEARNING_RATE * grad_hidden * state[i]
            self.b1[j] -= LEARNING_RATE * grad_hidden

    def save(self):
        data = {"w1": self.w1, "b1": self.b1,
                "w2": self.w2, "b2": self.b2}
        with open(MODEL_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def load(self):
        if not ialab.path.exists(MODEL_FILE):
            return False
        try:
            with open(MODEL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if (len(data["w1"]) != HIDDEN or len(data["w2"]) != OUTPUTS):
                return False
            self.w1, self.b1 = data["w1"], data["b1"]
            self.w2, self.b2 = data["w2"], data["b2"]
            return True
        except (OSError, ValueError, KeyError, TypeError):
            return False


class TicTacToeApp:
    def __init__(self, root):
        self.root = root
        root.title("Tres en raya — IA neuronal")
        root.resizable(False, False)
        self.net = NeuralNetwork()
        loaded = self.net.load()

        self.human = "X"
        self.ai = "O"
        self.board = [""] * 9
        self.ai_history = []
        self.games = 0
        self.wins = 0
        self.losses = 0
        self.draws = 0
        self.epsilon = 0.18

        tk.Label(root, text="TRES EN RAYA · IA QUE APRENDE",
                 font=("Segoe UI", 16, "bold")).pack(pady=(12, 4))
        tk.Label(root, text="Tú eres X · La red neuronal es O",
                 font=("Segoe UI", 10)).pack()

        board_frame = tk.Frame(root, padx=12, pady=12)
        board_frame.pack()
        self.buttons = []
        for i in range(9):
            b = tk.Button(board_frame, text="", font=("Segoe UI", 25, "bold"),
                          width=4, height=2, command=lambda n=i: self.human_move(n))
            b.grid(row=i // 3, column=i % 3, padx=3, pady=3)
            self.buttons.append(b)

        self.status = tk.Label(root, text="Tu turno. Haz una jugada.",
                               font=("Segoe UI", 11, "bold"))
        self.status.pack(pady=3)
        self.stats = tk.Label(root, text="", font=("Segoe UI", 9))
        self.stats.pack(pady=3)
        self.info = tk.Label(root, text="", font=("Segoe UI", 9), fg="#555")
        self.info.pack(pady=(0, 8))

        controls = tk.Frame(root)
        controls.pack(pady=(0, 12))
        tk.Button(controls, text="Nueva partida", command=self.new_game).pack(side="left", padx=4)
        tk.Button(controls, text="Reiniciar aprendizaje", command=self.reset_learning).pack(side="left", padx=4)

        self.update_stats()
        self.info.config(text=("He cargado lo que ya había aprendido." if loaded
                               else "Red neuronal nueva: todavía no ha aprendido."))
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def encode(self, board):
        return [1.0 if cell == self.ai else -1.0 if cell == self.human else 0.0
                for cell in board]

    def winner(self, board):
        lines = ((0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6))
        for a, b, c in lines:
            if board[a] and board[a] == board[b] == board[c]:
                return board[a]
        return None

    def legal_moves(self):
        return [i for i, cell in enumerate(self.board) if not cell]

    def ai_move(self):
        state = self.encode(self.board)
        legal = self.legal_moves()
        values = self.net.values(state)
        if random.random() < self.epsilon:
            action = random.choice(legal)
        else:
            action = max(legal, key=lambda i: values[i])
        self.ai_history.append((state, action))
        self.board[action] = self.ai
        self.refresh_board()

        if self.finish_if_needed():
            return
        self.status.config(text="Tu turno. Haz una jugada.")

    def human_move(self, index):
        if self.board[index] or self.winner(self.board) or not self.legal_moves():
            return
        self.board[index] = self.human
        self.refresh_board()
        if self.finish_if_needed():
            return
        self.status.config(text="La IA está pensando…")
        self.root.after(180, self.ai_move)

    def finish_if_needed(self):
        win = self.winner(self.board)
        if win == self.human:
            self.end_game(-1.0, "Has ganado. La IA recibe una recompensa negativa (−1).")
            return True
        if win == self.ai:
            self.end_game(1.0, "¡La IA ha ganado! Recibe una recompensa positiva (+1).")
            return True
        if not self.legal_moves():
            self.end_game(0.0, "Empate. La recompensa es 0.")
            return True
        return False

    def end_game(self, reward, message):
        self.games += 1
        if reward > 0:
            self.wins += 1
        elif reward < 0:
            self.losses += 1
        else:
            self.draws += 1

        # Aprendizaje por refuerzo al terminar la partida:
        # las decisiones de la IA reciben parte de la recompensa final.
        count = len(self.ai_history)
        for position, (state, action) in enumerate(self.ai_history):
            target = reward * (DISCOUNT ** (count - position - 1))
            for _ in range(35):
                self.net.train_one(state, action, target)

        self.net.save()
        self.update_stats()
        self.status.config(text=message)
        for b in self.buttons:
            b.config(state="disabled")

    def refresh_board(self):
        for i, b in enumerate(self.buttons):
            b.config(text=self.board[i],
                     fg=("#1769aa" if self.board[i] == "X" else "#c45b25"),
                     state=("disabled" if self.board[i] else "normal"))

    def new_game(self):
        self.board = [""] * 9
        self.ai_history = []
        for b in self.buttons:
            b.config(text="", state="normal")
        self.status.config(text="Tu turno. Haz una jugada.")

    def update_stats(self):
        self.stats.config(text=f"Partidas: {self.games}   Victorias IA: {self.wins}   "
                               f"Derrotas IA: {self.losses}   Empates: {self.draws}   "
                               f"Exploración: {int(self.epsilon * 100)}%")

    def reset_learning(self):
        if not messagebox.askyesno("Reiniciar", "¿Borrar todo lo aprendido y empezar de cero?"):
            return
        self.net = NeuralNetwork()
        self.games = self.wins = self.losses = self.draws = 0
        self.epsilon = 0.18
        self.net.save()
        self.update_stats()
        self.info.config(text="Aprendizaje reiniciado. La red vuelve a estar en blanco.")
        self.new_game()

    def close(self):
        self.net.save()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = TicTacToeApp(window)
    window.mainloop()
