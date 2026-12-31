import tkinter as tk
from tkinter import ttk, messagebox
import random
import json
import ialab

# Snake IA: Q-learning tabular. No necesita instalar librerias externas.
CELL = 20
COLS, ROWS = 20, 20
MODEL_FILE = "snake_ia_modelo.json"
ACTIONS = (0, 1, 2)  # recto, girar a la derecha, girar a la izquierda
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]  # derecha, abajo, izquierda, arriba


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [(COLS // 2, ROWS // 2), (COLS // 2 - 1, ROWS // 2)]
        self.direction = 0
        self.score = 0
        self.steps = 0
        self.dead = False
        self.food = None
        self.place_food()

    def place_food(self):
        free = [(x, y) for x in range(COLS) for y in range(ROWS)
                if (x, y) not in self.snake]
        self.food = random.choice(free) if free else None

    def turn(self, action):
        self.direction = (self.direction + (1 if action == 1 else -1 if action == 2 else 0)) % 4
        dx, dy = DIRS[self.direction]
        head = (self.snake[0][0] + dx, self.snake[0][1] + dy)
        eating = head == self.food
        body = self.snake if eating else self.snake[:-1]
        if (head[0] < 0 or head[0] >= COLS or head[1] < 0 or head[1] >= ROWS
                or head in body):
            self.dead = True
            return -10.0, True
        old_distance = abs(self.snake[0][0] - self.food[0]) + abs(self.snake[0][1] - self.food[1])
        self.snake.insert(0, head)
        if eating:
            self.score += 1
            self.place_food()
            reward = 10.0
        else:
            self.snake.pop()
            new_distance = abs(head[0] - self.food[0]) + abs(head[1] - self.food[1])
            reward = 0.2 if new_distance < old_distance else -0.2
            # Evita que aprenda a recorrer los bordes como estrategia por defecto.
            old_edge = min(self.snake[0][0], COLS - 1 - self.snake[0][0],
                           self.snake[0][1], ROWS - 1 - self.snake[0][1])
            new_edge = min(head[0], COLS - 1 - head[0], head[1], ROWS - 1 - head[1])
            if new_edge < 3 and new_edge < old_edge:
                reward -= 0.12
            elif new_edge > old_edge and old_edge < 3:
                reward += 0.12
        self.steps += 1
        if self.steps > COLS * ROWS * 4:
            self.dead = True
            return reward - 2, True
        return reward, False

    def state(self):
        hx, hy = self.snake[0]
        dx, dy = DIRS[self.direction]
        left_dir = DIRS[(self.direction - 1) % 4]
        right_dir = DIRS[(self.direction + 1) % 4]

        def danger(direction):
            nx, ny = hx + direction[0], hy + direction[1]
            return int(nx < 0 or nx >= COLS or ny < 0 or ny >= ROWS
                       or (nx, ny) in self.snake[:-1])

        def wall_distance(direction):
            nx, ny = hx + direction[0], hy + direction[1]
            distance = min(nx, COLS - 1 - nx, ny, ROWS - 1 - ny)
            return 0 if distance <= 1 else 1 if distance <= 4 else 2

        fx, fy = self.food
        vx, vy = fx - hx, fy - hy
        # La IA percibe comida, peligros y cercanía a las paredes.
        forward_food = int(vx * dx + vy * dy > 0)
        backward_food = int(vx * dx + vy * dy < 0)
        left_food = int(vx * (-dy) + vy * dx > 0)
        right_food = int(vx * dy + vy * (-dx) > 0)
        return (danger((dx, dy)), danger(right_dir), danger(left_dir),
                forward_food, backward_food, left_food, right_food,
                wall_distance((dx, dy)), wall_distance(right_dir),
                wall_distance(left_dir))


class SnakeAI:
    def __init__(self):
        self.q = {}
        self.alpha = 0.18
        self.gamma = 0.92
        self.epsilon = 1.0

    def key(self, state):
        return "".join(map(str, state))

    def values(self, state):
        k = self.key(state)
        if k not in self.q:
            self.q[k] = [0.0, 0.0, 0.0]
        return self.q[k]

    def choose(self, state, explore=True):
        if explore and random.random() < self.epsilon:
            return random.choice(ACTIONS)
        vals = self.values(state)
        best = max(vals)
        choices = [i for i, v in enumerate(vals) if v == best]
        return random.choice(choices)

    def learn(self, state, action, reward, next_state, done):
        current = self.values(state)
        target = reward if done else reward + self.gamma * max(self.values(next_state))
        current[action] += self.alpha * (target - current[action])

    def save(self):
        with open(MODEL_FILE, "w", encoding="utf-8") as f:
            json.dump({"q": self.q, "epsilon": self.epsilon}, f)

    def load(self):
        if not ialab.path.exists(MODEL_FILE):
            return False
        try:
            with open(MODEL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.q = data.get("q", {})
            self.epsilon = float(data.get("epsilon", 0.08))
            return True
        except (OSError, ValueError, TypeError):
            return False


class App:
    def __init__(self, root):
        self.root = root
        root.title("Snake IA - Q-learning")
        root.resizable(False, False)
        self.ai = SnakeAI()
        loaded = self.ai.load()
        if not loaded:
            self.ai.epsilon = 1.0
        self.game = SnakeGame()
        self.mode = "idle"
        self.training_target = 0
        self.trained = 0
        self.training_wins = 0
        self.play_job = None

        outer = ttk.Frame(root, padding=10)
        outer.grid()
        self.canvas = tk.Canvas(outer, width=COLS * CELL, height=ROWS * CELL,
                                bg="#111827", highlightthickness=0)
        self.canvas.grid(row=0, column=0, columnspan=3)
        self.status = ttk.Label(outer, text="Modelo cargado." if loaded else "Modelo nuevo: todavía no ha aprendido.")
        self.status.grid(row=1, column=0, columnspan=3, sticky="w", pady=(8, 4))
        self.score_label = ttk.Label(outer, text="Puntos: 0")
        self.score_label.grid(row=2, column=0, sticky="w")
        self.train_button = ttk.Button(outer, text="Entrenar 10.000 partidas", command=self.start_training)
        self.train_button.grid(row=3, column=0, sticky="ew", pady=6)
        self.play_button = ttk.Button(outer, text="Ver cómo juega", command=self.start_play)
        self.play_button.grid(row=3, column=1, sticky="ew", padx=5, pady=6)
        self.stop_button = ttk.Button(outer, text="Detener", command=self.stop)
        self.stop_button.grid(row=3, column=2, sticky="ew", pady=6)
        self.root.bind("<space>", lambda _e: self.start_play())
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        for x in range(0, COLS * CELL, CELL):
            self.canvas.create_line(x, 0, x, ROWS * CELL, fill="#263244")
        for y in range(0, ROWS * CELL, CELL):
            self.canvas.create_line(0, y, COLS * CELL, y, fill="#263244")
        if self.game.food:
            x, y = self.game.food
            self.canvas.create_oval(x*CELL+3, y*CELL+3, (x+1)*CELL-3, (y+1)*CELL-3, fill="#f97316", outline="")
        for i, (x, y) in enumerate(self.game.snake):
            color = "#4ade80" if i == 0 else "#16a34a"
            self.canvas.create_rectangle(x*CELL+1, y*CELL+1, (x+1)*CELL-1, (y+1)*CELL-1, fill=color, outline="")
        self.score_label.config(text=f"Puntos: {self.game.score}")

    def start_training(self):
        if self.mode != "idle":
            return
        self.mode = "training"
        self.trained = 0
        self.training_target = 10000
        self.train_button.config(state="disabled")
        self.play_button.config(state="disabled")
        self.status.config(text="Entrenando... puedes detenerlo; se guarda cada 100 partidas.")
        self.training_chunk()

    def training_chunk(self):
        if self.mode != "training":
            return
        end = min(self.trained + 100, self.training_target)
        while self.trained < end:
            game = SnakeGame()
            while not game.dead:
                state = game.state()
                action = self.ai.choose(state, explore=True)
                reward, done = game.turn(action)
                next_state = game.state()
                self.ai.learn(state, action, reward, next_state, done)
            self.trained += 1
            self.training_wins += game.score
        self.ai.epsilon = max(0.06, self.ai.epsilon * 0.997)
        self.ai.save()
        self.status.config(text=f"Entrenamiento: {self.trained:,}/{self.training_target:,} partidas | comida total: {self.training_wins:,} | estados: {len(self.ai.q):,}")
        if self.trained >= self.training_target:
            self.mode = "idle"
            self.status.config(text=f"¡Entrenamiento terminado! {self.trained:,} partidas. Modelo guardado.")
            self.train_button.config(state="normal")
            self.play_button.config(state="normal")
            return
        self.root.after(1, self.training_chunk)

    def start_play(self):
        if self.mode != "idle":
            return
        self.mode = "play"
        self.game = SnakeGame()
        self.status.config(text="La IA está jugando. Pulsa Detener para parar.")
        self.draw()
        self.play_step()

    def play_step(self):
        if self.mode != "play":
            return
        state = self.game.state()
        action = self.ai.choose(state, explore=False)
        _, done = self.game.turn(action)
        self.draw()
        if done:
            self.status.config(text=f"Partida terminada. Puntuación: {self.game.score}.")
            self.mode = "idle"
            return
        # Espera 180 ms después de cada movimiento antes de volver a decidir.
        self.play_job = self.root.after(180, self.play_step)

    def stop(self):
        if self.mode == "play" and self.play_job is not None:
            self.root.after_cancel(self.play_job)
        was_training = self.mode == "training"
        self.mode = "idle"
        self.ai.save()
        self.train_button.config(state="normal")
        self.play_button.config(state="normal")
        self.status.config(text="Entrenamiento detenido. Modelo guardado." if was_training else "Partida detenida. Modelo guardado.")


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
