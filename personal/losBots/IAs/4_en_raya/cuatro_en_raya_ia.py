import tkinter as tk
from tkinter import messagebox
import ialab, json, math, random

ROWS, COLS = 6, 7
HIDDEN = 48
RATE = 0.015
DISCOUNT = 0.94
MODEL = ialab.path.join(ialab.path.dirname(ialab.path.abspath(__file__)), "neuronas_cuatro_en_raya.json")

def tanh(x):
    return math.tanh(max(-20.0, min(20.0, x)))

class Brain:
    def __init__(self):
        self.w1 = [[random.uniform(-0.12, 0.12) for _ in range(ROWS*COLS)] for _ in range(HIDDEN)]
        self.b1 = [0.0] * HIDDEN
        self.w2 = [[random.uniform(-0.12, 0.12) for _ in range(HIDDEN)] for _ in range(COLS)]
        self.b2 = [0.0] * COLS

    def forward(self, state):
        h = [tanh(self.b1[j] + sum(self.w1[j][i]*state[i] for i in range(len(state))))
             for j in range(HIDDEN)]
        out = [self.b2[k] + sum(self.w2[k][j]*h[j] for j in range(HIDDEN)) for k in range(COLS)]
        return h, out

    def train(self, state, action, target):
        h, out = self.forward(state)
        error = out[action] - target
        grad = 2.0 * error
        old = self.w2[action][:]
        for j in range(HIDDEN):
            self.w2[action][j] -= RATE * grad * h[j]
        self.b2[action] -= RATE * grad
        for j in range(HIDDEN):
            gh = grad * old[j] * (1.0-h[j]*h[j])
            for i in range(len(state)):
                self.w1[j][i] -= RATE * gh * state[i]
            self.b1[j] -= RATE * gh

    def save(self):
        with open(MODEL, "w", encoding="utf-8") as f:
            json.dump({"w1":self.w1,"b1":self.b1,"w2":self.w2,"b2":self.b2}, f)

    def load(self):
        try:
            with open(MODEL, encoding="utf-8") as f: d=json.load(f)
            if len(d["w1"]) != HIDDEN or len(d["w2"]) != COLS: return False
            self.w1,self.b1,self.w2,self.b2=d["w1"],d["b1"],d["w2"],d["b2"]
            return True
        except (OSError, ValueError, KeyError, TypeError):
            return False

class ConnectFour:
    def __init__(self, root):
        self.root=root
        root.title("Cuatro en raya — IA neuronal")
        root.resizable(False,False)
        self.brain=Brain()
        loaded=self.brain.load()
        self.ai="O"
        self.human="X"
        self.games=self.ai_wins=self.human_wins=self.draws=0
        self.epsilon=0.15

        tk.Label(root,text="CUATRO EN RAYA · IA QUE APRENDE",font=("Segoe UI",16,"bold")).pack(pady=(12,4))
        tk.Label(root,text="Tú: rojo (X)   ·   IA: amarillo (O)   ·   7 columnas",font=("Segoe UI",10)).pack()
        self.canvas=tk.Canvas(root,width=490,height=430,bg="#1769aa",highlightthickness=0)
        self.canvas.pack(padx=12,pady=10)
        self.canvas.bind("<Button-1>",self.click)
        self.status=tk.Label(root,text="Tu turno: elige una columna.",font=("Segoe UI",11,"bold"))
        self.status.pack(pady=3)
        self.stats=tk.Label(root,font=("Segoe UI",9))
        self.stats.pack(pady=3)
        self.info=tk.Label(root,font=("Segoe UI",9),fg="#555")
        self.info.pack(pady=(0,8))
        bar=tk.Frame(root); bar.pack(pady=(0,12))
        tk.Button(bar,text="Nueva partida",command=self.new_game).pack(side="left",padx=4)
        tk.Button(bar,text="Reiniciar aprendizaje",command=self.reset).pack(side="left",padx=4)
        self.new_game()
        self.info.config(text="He cargado el cerebro guardado." if loaded else "Cerebro nuevo: todavía no ha aprendido.")
        self.root.protocol("WM_DELETE_WINDOW",self.close)

    def encode(self):
        return [1.0 if x=="O" else -1.0 if x=="X" else 0.0 for row in self.board for x in row]

    def legal(self):
        return [c for c in range(COLS) if self.board[0][c]==""]

    def drop(self,col,token):
        for r in range(ROWS-1,-1,-1):
            if not self.board[r][col]:
                self.board[r][col]=token
                return r
        return None

    def winner(self,token):
        for r in range(ROWS):
            for c in range(COLS):
                if self.board[r][c]!=token: continue
                for dr,dc in ((0,1),(1,0),(1,1),(1,-1)):
                    cells=[]
                    for n in range(4):
                        rr,cc=r+dr*n,c+dc*n
                        if 0<=rr<ROWS and 0<=cc<COLS: cells.append(self.board[rr][cc])
                    if len(cells)==4 and all(x==token for x in cells): return True
        return False

    def draw(self):
        self.canvas.delete("all")
        for r in range(ROWS):
            for c in range(COLS):
                x,y= c*70+7, r*70+7
                color="#e53935" if self.board[r][c]=="X" else "#ffd54f" if self.board[r][c]=="O" else "#f4f4f4"
                self.canvas.create_oval(x,y,x+56,y+56,fill=color,outline="#114b7b",width=2)

    def click(self,event):
        if self.finished or self.thinking: return
        col=event.x//70
        if col not in self.legal(): return
        state=self.encode()
        self.drop(col,"X")
        self.draw()
        if self.winner("X"):
            self.finish(-1,"¡Has ganado! La IA recibe −1.")
            return
        if not self.legal():
            self.finish(0,"Empate. Recompensa 0.")
            return
        self.status.config(text="La IA está pensando…")
        self.thinking=True
        self.root.after(180,self.ai_move)

    def ai_move(self):
        state=self.encode()
        legal=self.legal()
        _,values=self.brain.forward(state)
        if random.random()<self.epsilon:
            col=random.choice(legal)
        else:
            col=max(legal,key=lambda c:values[c])
        self.history.append((state,col))
        self.drop(col,"O")
        self.draw()
        self.thinking=False
        if self.winner("O"):
            self.finish(1,"¡La IA ha ganado! Recompensa +1.")
        elif not self.legal():
            self.finish(0,"Empate. Recompensa 0.")
        else:
            self.status.config(text="Tu turno: elige una columna.")

    def finish(self,reward,message):
        self.finished=True
        self.games+=1
        if reward>0:self.ai_wins+=1
        elif reward<0:self.human_wins+=1
        else:self.draws+=1
        count=len(self.history)
        for pos,(state,action) in enumerate(self.history):
            target=reward*(DISCOUNT**(count-pos-1))
            for _ in range(30): self.brain.train(state,action,target)
        self.brain.save()
        self.status.config(text=message)
        self.update_stats()

    def update_stats(self):
        self.stats.config(text=f"Partidas: {self.games}   Victorias IA: {self.ai_wins}   "
                               f"Derrotas IA: {self.human_wins}   Empates: {self.draws}")

    def new_game(self):
        self.board=[[""]*COLS for _ in range(ROWS)]
        self.history=[]
        self.finished=False
        self.thinking=False
        self.draw()
        self.status.config(text="Tu turno: elige una columna.")

    def reset(self):
        if not messagebox.askyesno("Reiniciar","¿Borrar todo lo aprendido?"): return
        self.brain=Brain()
        self.games=self.ai_wins=self.human_wins=self.draws=0
        self.brain.save()
        self.update_stats()
        self.info.config(text="Cerebro reiniciado.")
        self.new_game()

    def close(self):
        self.brain.save()
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk()
    app=ConnectFour(root)
    root.mainloop()
