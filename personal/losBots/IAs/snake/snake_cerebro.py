import random
import json
import os

# Snake IA: Q-learning tabular. No necesita instalar librerias externas.
CELL = 20
COLS, ROWS = 20, 20
MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snake_ia_modelo.json")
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
        if not os.path.exists(MODEL_FILE):
            return False
        try:
            with open(MODEL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.q = data.get("q", {})
            self.epsilon = float(data.get("epsilon", 0.08))
            return True
        except (OSError, ValueError, TypeError):
            return False


