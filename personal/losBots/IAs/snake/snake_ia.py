import tkinter as tk
from tkinter import ttk
from snake_cerebro import SnakeGame, SnakeAI, COLS, ROWS, CELL, DIRS

class SnakeApp:
    def __init__(self, root):
        self.root = root
        root.title("Snake IA")
        root.resizable(False, False)
        self.ai = SnakeAI()
        loaded = self.ai.load()
        self.game = SnakeGame()
        self.mode = "idle"
        self.job = None
        self.current_action = 0
        self.pending_action = 0
        self.decision_pending = False
        self.decision_ready = False
        self.game_ms = tk.IntVar(value=180)
        self.reaction_ms = tk.IntVar(value=180)

        frame = ttk.Frame(root, padding=10)
        frame.grid()
        self.canvas = tk.Canvas(frame, width=COLS*CELL, height=ROWS*CELL,
                                bg="#111827", highlightthickness=0)
        self.canvas.grid(row=0, column=0, columnspan=3)
        self.status = ttk.Label(frame, text="Modelo cargado." if loaded else "Modelo nuevo: entrena primero o prueba la IA.")
        self.status.grid(row=1, column=0, columnspan=3, sticky="w", pady=6)
        self.score = ttk.Label(frame, text="Puntos: 0")
        self.score.grid(row=2, column=0, sticky="w")
        ttk.Button(frame, text="Ver jugar a la IA", command=self.start_ai).grid(row=3, column=0, sticky="ew", pady=6)
        ttk.Button(frame, text="Jugar tú (flechas)", command=self.start_human).grid(row=3, column=1, sticky="ew", padx=5)
        ttk.Button(frame, text="Detener", command=self.stop).grid(row=3, column=2, sticky="ew")
        controls = ttk.LabelFrame(frame, text="Velocidades", padding=8)
        controls.grid(row=4, column=0, columnspan=3, sticky="ew")
        ttk.Label(controls, text="Velocidad del juego (ms)").grid(row=0, column=0, sticky="w")
        ttk.Label(controls, text="Reacción IA (ms)").grid(row=2, column=0, sticky="w")
        ttk.Scale(controls, from_=30, to=1000, variable=self.game_ms).grid(row=1, column=0, sticky="ew")
        ttk.Scale(controls, from_=30, to=1500, variable=self.reaction_ms).grid(row=3, column=0, sticky="ew")
        controls.columnconfigure(0, weight=1)
        self.root.bind("<Up>", lambda e: self.human_turn(3))
        self.root.bind("<Right>", lambda e: self.human_turn(0))
        self.root.bind("<Down>", lambda e: self.human_turn(1))
        self.root.bind("<Left>", lambda e: self.human_turn(2))
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        for x in range(0, COLS*CELL, CELL):
            self.canvas.create_line(x, 0, x, ROWS*CELL, fill="#263244")
        for y in range(0, ROWS*CELL, CELL):
            self.canvas.create_line(0, y, COLS*CELL, y, fill="#263244")
        if self.game.food:
            x,y = self.game.food
            self.canvas.create_oval(x*CELL+3,y*CELL+3,(x+1)*CELL-3,(y+1)*CELL-3,fill="#f97316",outline="")
        for i,(x,y) in enumerate(self.game.snake):
            c = "#4ade80" if i == 0 else "#16a34a"
            self.canvas.create_rectangle(x*CELL+1,y*CELL+1,(x+1)*CELL-1,(y+1)*CELL-1,fill=c,outline="")
        self.score.config(text=f"Puntos: {self.game.score}")

    def start_human(self):
        self.stop()
        self.game = SnakeGame()
        self.mode = "human"
        self.status.config(text="¡Tú controlas la serpiente! Usa las flechas del teclado.")
        self.draw()
        self.schedule_human()

    def human_turn(self, direction):
        if self.mode != "human":
            return
        # Impide girar directamente 180 grados.
        if (direction - self.game.direction) % 4 == 2:
            return
        self.game.direction = direction
        self.step_human()

    def step_human(self):
        if self.mode != "human":
            return
        _, done = self.game.turn(0)
        self.draw()
        if done:
            self.mode = "idle"
            self.status.config(text=f"¡Fin! Puntuación: {self.game.score}.")
            return

    def schedule_human(self):
        if self.mode == "human":
            self.job = self.root.after(max(30,int(self.game_ms.get())), self.auto_human_step)

    def auto_human_step(self):
        if self.mode != "human":
            return
        _, done = self.game.turn(0)
        self.draw()
        if done:
            self.mode = "idle"
            self.status.config(text=f"¡Fin! Puntuación: {self.game.score}.")
        else:
            self.schedule_human()

    def start_ai(self):
        self.stop()
        self.game = SnakeGame()
        self.mode = "ai"
        self.current_action = 0
        self.decision_pending = False
        self.decision_ready = False
        self.status.config(text="La IA está jugando.")
        self.draw()
        self.request_decision()
        self.ai_tick()

    def request_decision(self):
        if self.mode != "ai" or self.decision_pending:
            return
        self.decision_pending = True
        state = self.game.state()
        self.root.after(max(30,int(self.reaction_ms.get())),
                        lambda st=state: self.finish_decision(st))

    def finish_decision(self, state):
        if self.mode != "ai":
            return
        self.pending_action = self.ai.choose(state, explore=False)
        self.decision_ready = True
        self.decision_pending = False

    def ai_tick(self):
        if self.mode != "ai":
            return
        # Si una decisión termina justo cuando toca mover, se aplica primero.
        if self.decision_ready:
            self.current_action = self.pending_action
            self.decision_ready = False
        _, done = self.game.turn(self.current_action)
        self.draw()
        if done:
            self.mode = "idle"
            self.status.config(text=f"La IA terminó. Puntuación: {self.game.score}.")
            return
        if not self.decision_pending and not self.decision_ready:
            self.request_decision()
        self.job = self.root.after(max(30,int(self.game_ms.get())), self.ai_tick)

    def stop(self):
        if self.job is not None:
            try: self.root.after_cancel(self.job)
            except tk.TclError: pass
            self.job = None
        self.mode = "idle"
        self.decision_pending = False
        self.decision_ready = False
        self.ai.save()

if __name__ == "__main__":
    root = tk.Tk()
    SnakeApp(root)
    root.mainloop()
