import tkinter as tk
from tkinter import messagebox
from cerebro import CerebroAdivinador


class AdivinadoraApp:
    def __init__(self, root):
        self.root = root
        self.root.title("IA Adivinadora")
        self.root.geometry("560x440")
        self.root.minsize(480, 400)
        self.cerebro = CerebroAdivinador()
        self.numero_actual = None

        self.fondo = "#111827"
        self.panel = "#1f2937"
        self.texto = "#f9fafb"
        self.secundario = "#cbd5e1"
        root.configure(bg=self.fondo)

        tk.Label(
            root, text="🧠 IA ADIVINADORA", font=("Segoe UI", 22, "bold"),
            bg=self.fondo, fg=self.texto
        ).pack(pady=(22, 4))

        tk.Label(
            root,
            text="Piensa un número entero. No hay mínimo ni máximo.",
            font=("Segoe UI", 11), bg=self.fondo, fg=self.secundario
        ).pack(pady=(0, 18))

        self.panel_principal = tk.Frame(root, bg=self.panel, padx=24, pady=20)
        self.panel_principal.pack(fill="both", expand=True, padx=28, pady=8)

        tk.Label(
            self.panel_principal, text="¿Es este tu número?",
            font=("Segoe UI", 12), bg=self.panel, fg=self.secundario
        ).pack()

        self.numero_label = tk.Label(
            self.panel_principal, text="Pulsa «Empezar»",
            font=("Segoe UI", 36, "bold"), bg=self.panel, fg="#60a5fa"
        )
        self.numero_label.pack(pady=12)

        self.estado = tk.Label(
            self.panel_principal, text="Estoy preparado para pensar.",
            font=("Segoe UI", 10), bg=self.panel, fg=self.secundario,
            wraplength=440
        )
        self.estado.pack(pady=(0, 14))

        self.botones = tk.Frame(self.panel_principal, bg=self.panel)
        self.botones.pack()

        self.boton_menor = self.crear_boton("<  Mi número es menor", "#b45309",
                                             lambda: self.responder("<"))
        self.boton_igual = self.crear_boton("=  ¡Has acertado!", "#15803d",
                                             lambda: self.responder("="))
        self.boton_mayor = self.crear_boton(">  Mi número es mayor", "#1d4ed8",
                                             lambda: self.responder(">"))

        self.boton_menor.pack(fill="x", pady=4)
        self.boton_igual.pack(fill="x", pady=4)
        self.boton_mayor.pack(fill="x", pady=4)

        self.boton_empezar = tk.Button(
            root, text="Empezar / Nueva partida", command=self.empezar,
            font=("Segoe UI", 11, "bold"), bg="#7c3aed", fg="white",
            activebackground="#6d28d9", activeforeground="white",
            relief="flat", padx=16, pady=10
        )
        self.boton_empezar.pack(pady=(8, 4))

        self.estadisticas = tk.Label(
            root, text="", font=("Segoe UI", 9),
            bg=self.fondo, fg=self.secundario
        )
        self.estadisticas.pack(pady=(0, 12))

        self.actualizar_estadisticas()
        self.activar_respuestas(False)

    def crear_boton(self, texto, color, comando):
        return tk.Button(
            self.botones, text=texto, command=comando,
            font=("Segoe UI", 11, "bold"), bg=color, fg="white",
            activebackground=color, activeforeground="white",
            relief="flat", padx=12, pady=9, cursor="hand2"
        )

    def activar_respuestas(self, activar):
        estado = "normal" if activar else "disabled"
        for boton in (self.boton_menor, self.boton_igual, self.boton_mayor):
            boton.config(state=estado)

    def empezar(self):
        self.cerebro.reiniciar_partida()
        self.estado.config(text="Estoy buscando... Dame una pista después de cada intento.")
        self.siguiente_intento()

    def siguiente_intento(self):
        try:
            self.numero_actual = self.cerebro.pensar()
        except RuntimeError as error:
            messagebox.showerror("No puedo continuar", str(error))
            self.activar_respuestas(False)
            return

        self.numero_label.config(text=f"{self.numero_actual:,}".replace(",", " "))
        self.estado.config(
            text=f"Intento {self.cerebro.intentos}. ¿Tu número es menor, igual o mayor?"
        )
        self.activar_respuestas(True)

    def responder(self, respuesta):
        try:
            resultado = self.cerebro.recibir_respuesta(respuesta)
        except ValueError as error:
            messagebox.showwarning("Pista contradictoria", str(error))
            return

        if resultado == "acierto":
            self.activar_respuestas(False)
            self.estado.config(
                text=f"¡Lo conseguí en {self.cerebro.intentos} intento(s)! 🎉"
            )
            self.actualizar_estadisticas()
            messagebox.showinfo(
                "¡Adiviné!",
                f"Tu número era {self.numero_actual}.\n"
                f"Lo adiviné en {self.cerebro.intentos} intento(s)."
            )
        else:
            self.siguiente_intento()

    def actualizar_estadisticas(self):
        datos = self.cerebro.estadisticas()
        if datos["partidas"]:
            texto = (
                f"Partidas ganadas: {datos['partidas']}   ·   "
                f"Media: {datos['media_intentos']:.1f} intentos"
            )
        else:
            texto = "Todavía no tiene partidas registradas."
        self.estadisticas.config(text=texto)


if __name__ == "__main__":
    ventana = tk.Tk()
    app = AdivinadoraApp(ventana)
    ventana.mainloop()
