import tkinter as tk
from tkinter import ttk, messagebox
import random
import json
import ialab

# Archivos junto a este programa:
#   laberinto.txt            -> mapa editable
#   laberinto_ia_modelo.json -> conocimientos de la IA

BASE_DIR = ialab.path.dirname(ialab.path.abspath(__file__))
MAZE_FILE = ialab.path.join(BASE_DIR, "laberinto.txt")
MODEL_FILE = ialab.path.join(BASE_DIR, "laberinto_ia_modelo.json")

ACTIONS = [(0, -1), (1, 0), (0, 1), (-1, 0)]
ACTION_NAMES = ["arriba", "derecha", "abajo", "izquierda"]
MAX_STEPS_PER_EPISODE = 1200


def generate_maze(width=21, height=21):
    """Genera un laberinto aleatorio perfecto mediante backtracking."""
    width = max(5, width)
    height = max(5, height)
    if width % 2 == 0:
        width += 1
    if height % 2 == 0:
        height += 1

    grid = [["#" for _ in range(width)] for _ in range(height)]
    start = (1, 1)
    grid[start[1]][start[0]] = "."

    stack = [start]
    visited = {start}
    while stack:
        x, y = stack[-1]
        options = []
        for dx, dy in ((0, -2), (2, 0), (0, 2), (-2, 0)):
            nx, ny = x + dx, y + dy
            if 1 <= nx < width - 1 and 1 <= ny < height - 1 and (nx, ny) not in visited:
                options.append((nx, ny, dx, dy))
        if not options:
            stack.pop()
            continue
        nx, ny, dx, dy = random.choice(options)
        grid[y + dy // 2][x + dx // 2] = "."
        grid[ny][nx] = "."
        visited.add((nx, ny))
        stack.append((nx, ny))

    goal = (width - 2, height - 2)
    grid[start[1]][start[0]] = "S"
    grid[goal[1]][goal[0]] = "G"
    return "\n".join("".join(row) for row in grid) + "\n"


class Maze:
    def __init__(self, text):
        lines = [line.rstrip("\r") for line in text.splitlines() if line.strip()]
        if not lines:
            raise ValueError("El archivo del laberinto está vacío.")
        width = len(lines[0])
        if width == 0 or any(len(line) != width for line in lines):
            raise ValueError("Todas las filas del laberinto deben tener la misma longitud.")
        allowed = set("#. SG")
        for y, line in enumerate(lines):
            for x, char in enumerate(line):
                if char not in allowed:
                    raise ValueError(f"Carácter no válido {char!r} en fila {y + 1}, columna {x + 1}.")
        starts = [(x, y) for y, line in enumerate(lines) for x, c in enumerate(line) if c == "S"]
        goals = [(x, y) for y, line in enumerate(lines) for x, c in enumerate(line) if c == "G"]
        if len(starts) != 1:
            raise ValueError("El laberinto debe tener exactamente una S (inicio).")
        if len(goals) != 1:
            raise ValueError("El laberinto debe tener exactamente una G (meta).")
        self.grid = lines
        self.width = width
        self.height = len(lines)
        self.start = starts[0]
        self.goal = goals[0]

    def is_wall(self, x, y):
        return x < 0 or y < 0 or x >= self.width or y >= self.height or self.grid[y][x] == "#"


def load_or_create_maze():
    if not ialab.path.exists(MAZE_FILE):
        with open(MAZE_FILE, "w", encoding="utf-8") as f:
            f.write(generate_maze())
    with open(MAZE_FILE, "r", encoding="utf-8") as f:
        return Maze(f.read())


class MazeAI:
    def __init__(self):
        self.q = {}
        self.alpha = 0.22
        self.gamma = 0.94
        self.epsilon = 1.0

    @staticmethod
    def key(pos):
        return f"{pos[0]},{pos[1]}"

    def values(self, pos):
        key = self.key(pos)
        if key not in self.q:
            self.q[key] = [0.0, 0.0, 0.0, 0.0]
        return self.q[key]

    def choose(self, pos, explore=True):
        if explore and random.random() < self.epsilon:
            return random.randrange(4)
        vals = self.values(pos)
        best = max(vals)
        choices = [i for i, value in enumerate(vals) if value == best]
        return random.choice(choices)

    def learn(self, pos, action, reward, next_pos, done):
        values = self.values(pos)
        target = reward if done else reward + self.gamma * max(self.values(next_pos))
        values[action] += self.alpha * (target - values[action])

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


def take_step(maze, pos, action):
    dx, dy = ACTIONS[action]
    nxt = (pos[0] + dx, pos[1] + dy)
    if maze.is_wall(*nxt):
        return pos, -2.0, False
    if nxt == maze.goal:
        return nxt, 100.0, True
    return nxt, -0.15, False


class App:
    def __init__(self, root, maze, maze_error=None):
        self.root = root
        self.maze = maze
        root.title("IA de laberintos - Q-learning")
        root.resizable(False, False)
        self.ai = MazeAI()
        loaded = self.ai.load()
        self.pos = maze.start
        self.mode = "idle"
        self.episodes = 0
        self.target = 0
        self.moves = 0
        self.job = None

        self.cell = max(5, min(38, 720 // maze.width, 620 // maze.height))
        frame = ttk.Frame(root, padding=10)
        frame.grid()
        self.canvas = tk.Canvas(frame, width=maze.width*self.cell,
                                height=maze.height*self.cell,
                                bg="#172033", highlightthickness=0)
        self.canvas.grid(row=0, column=0, columnspan=3)
        initial = f"Laberinto: {maze.width} × {maze.height}. " + (
            "Modelo cargado." if loaded else "Modelo nuevo.")
        if maze_error:
            initial = maze_error + " Se ha generado un laberinto nuevo."
        self.status = ttk.Label(frame, text=initial, wraplength=720)
        self.status.grid(row=1, column=0, columnspan=3, sticky="w", pady=(8, 3))
        self.info = ttk.Label(frame, text="Episodios: 0 | Movimientos: 0")
        self.info.grid(row=2, column=0, columnspan=3, sticky="w")

        self.train_btn = ttk.Button(frame, text="Entrenar 5.000 episodios", command=self.start_training)
        self.train_btn.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        self.watch_btn = ttk.Button(frame, text="Ver cómo resuelve", command=self.start_watch)
        self.watch_btn.grid(row=3, column=1, sticky="ew", padx=5, pady=(8, 0))
        self.stop_btn = ttk.Button(frame, text="Detener", command=self.stop)
        self.stop_btn.grid(row=3, column=2, sticky="ew", pady=(8, 0))

        speed_frame = ttk.Frame(frame)
        speed_frame.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        ttk.Label(speed_frame, text="Pausa entre movimientos:").pack(side="left")
        self.speed = tk.IntVar(value=180)
        ttk.Scale(speed_frame, from_=30, to=1000, variable=self.speed,
                  orient="horizontal").pack(side="left", fill="x", expand=True, padx=8)
        self.speed_text = ttk.Label(speed_frame, text="180 ms")
        self.speed_text.pack(side="right")
        self.speed.trace_add("write", self.update_speed_text)
        self.draw()

    def update_speed_text(self, *_):
        self.speed_text.config(text=f"{int(self.speed.get())} ms")

    def draw(self):
        self.canvas.delete("all")
        c = self.cell
        for y, row in enumerate(self.maze.grid):
            for x, char in enumerate(row):
                x1, y1 = x*c, y*c
                color = "#334155" if char == "#" else "#f59e0b" if char == "G" else "#f8fafc"
                self.canvas.create_rectangle(x1, y1, x1+c, y1+c, fill=color, outline="#cbd5e1")
                if char == "S":
                    self.canvas.create_text(x1+c/2, y1+c/2, text="S", font=("Arial", max(6, c//2), "bold"), fill="#64748b")
                elif char == "G":
                    self.canvas.create_text(x1+c/2, y1+c/2, text="G", font=("Arial", max(6, c//2), "bold"), fill="#451a03")
        x, y = self.pos
        pad = max(1, c//6)
        self.canvas.create_oval(x*c+pad, y*c+pad, (x+1)*c-pad, (y+1)*c-pad,
                                fill="#2563eb", outline="#1e40af", width=2)
        self.info.config(text=f"Episodios: {self.episodes:,} | Movimientos: {self.moves}")

    def start_training(self):
        if self.mode != "idle":
            return
        self.mode = "training"
        self.episodes = 0
        self.target = 5000
        self.set_buttons(False)
        self.status.config(text="Entrenando en el laberinto del archivo... guardado cada 100 episodiialab.")
        self.training_chunk()

    def training_chunk(self):
        if self.mode != "training":
            return
        end = min(self.episodes + 100, self.target)
        while self.episodes < end:
            pos = self.maze.start
            for _ in range(MAX_STEPS_PER_EPISODE):
                action = self.ai.choose(pos, explore=True)
                nxt, reward, done = take_step(self.maze, pos, action)
                self.ai.learn(pos, action, reward, nxt, done)
                pos = nxt
                if done:
                    break
            self.episodes += 1
        self.ai.epsilon = max(0.04, self.ai.epsilon * 0.985)
        self.ai.save()
        self.status.config(text=f"Entrenando: {self.episodes:,}/{self.target:,} | estados: {len(self.ai.q):,}")
        if self.episodes >= self.target:
            self.mode = "idle"
            self.status.config(text="¡Entrenamiento terminado! Modelo guardado.")
            self.set_buttons(True)
        else:
            self.root.after(1, self.training_chunk)

    def start_watch(self):
        if self.mode != "idle":
            return
        self.mode = "watch"
        self.pos = self.maze.start
        self.moves = 0
        self.status.config(text="La IA está buscando la salida...")
        self.draw()
        self.watch_step()

    def watch_step(self):
        if self.mode != "watch":
            return
        action = self.ai.choose(self.pos, explore=False)
        nxt, reward, done = take_step(self.maze, self.pos, action)
        self.pos = nxt
        self.moves += 1
        self.draw()
        if done:
            self.status.config(text=f"¡Ha encontrado la salida en {self.moves} movimientos!")
            self.mode = "idle"
            return
        if self.moves >= MAX_STEPS_PER_EPISODE:
            self.status.config(text="No encontró la salida. Entrénala más o revisa que exista un camino.")
            self.mode = "idle"
            return
        self.job = self.root.after(max(20, int(self.speed.get())), self.watch_step)

    def set_buttons(self, enabled):
        state = "normal" if enabled else "disabled"
        self.train_btn.config(state=state)
        self.watch_btn.config(state=state)

    def stop(self):
        was_training = self.mode == "training"
        if self.job is not None:
            self.root.after_cancel(self.job)
            self.job = None
        self.mode = "idle"
        self.ai.save()
        self.set_buttons(True)
        self.status.config(text="Entrenamiento detenido. Modelo guardado." if was_training else "Detenido. Modelo guardado.")


if __name__ == "__main__":
    maze_error = None
    try:
        maze = load_or_create_maze()
    except (OSError, ValueError) as exc:
        maze_error = f"No se pudo leer laberinto.txt ({exc})."
        with open(MAZE_FILE, "w", encoding="utf-8") as f:
            f.write(generate_maze())
        maze = load_or_create_maze()

    root = tk.Tk()
    App(root, maze, maze_error)
    root.mainloop()
