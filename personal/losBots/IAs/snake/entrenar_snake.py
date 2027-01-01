import argparse
from snake_cerebro import SnakeGame, SnakeAI

def ask_int(prompt, default, minimum=1):
    while True:
        raw = input(f"{prompt} [{default}]: ").strip()
        if not raw:
            return default
        try:
            value = int(raw)
            if value >= minimum:
                return value
        except ValueError:
            pass
        print(f"Introduce un número entero igual o mayor que {minimum}.")

def main():
    print("=== ENTRENADOR DE SNAKE IA ===")
    print("¿Cómo quieres entrenarla?")
    print("1. Suave: explora poco (aprendizaje más conservador)")
    print("2. Equilibrado: exploración media (recomendado)")
    print("3. Explorador: prueba muchas decisiones distintas")
    print("4. Continuar desde el modelo guardado con exploración mínima")
    choice = input("Elige 1, 2, 3 o 4 [2]: ").strip() or "2"
    settings = {"1": 0.12, "2": 0.35, "3": 0.75, "4": 0.06}
    if choice not in settings:
        print("Opción no válida; usaré el modo equilibrado.")
        choice = "2"
    games = ask_int("¿Cuántas partidas quieres entrenar?", 10000)
    save_every = ask_int("¿Cada cuántas partidas guardar?", 100, 1)

    ai = SnakeAI()
    loaded = ai.load()
    if not loaded:
        print("No había modelo guardado: empezamos desde cero.")
    else:
        print("Modelo anterior cargado; continuaremos su aprendizaje.")
    ai.epsilon = settings[choice]
    print(f"Entrenando {games:,} partidas. Pulsa Ctrl+C para parar.")
    completed = 0
    total_food = 0
    try:
        for n in range(1, games + 1):
            game = SnakeGame()
            while not game.dead:
                state = game.state()
                action = ai.choose(state, explore=True)
                reward, done = game.turn(action)
                ai.learn(state, action, reward, game.state(), done)
            completed += 1
            total_food += game.score
            if n % save_every == 0 or n == games:
                ai.save()
                print(f"{n:,}/{games:,} partidas | comida: {total_food:,} | media: {total_food/completed:.2f} | estados: {len(ai.q):,}")
    except KeyboardInterrupt:
        ai.save()
        print(f"\nInterrumpido. Guardadas {completed:,} partidas completadas; modelo guardado.")
    finally:
        ai.save()
    print("Entrenamiento finalizado. Modelo guardado en snake_ia_modelo.json.")

if __name__ == "__main__":
    main()
