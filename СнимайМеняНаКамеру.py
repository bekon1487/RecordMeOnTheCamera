import tkinter as tk
import random
import math
from collections import deque

WIDTH = 950
HEIGHT = 680
FPS = 60

DIFFICULTIES = {
    "easy": {
        "name": "ЛЁГКИЙ",
        "cam_w": 280,
        "cam_h": 210,
        "zone_r": 65,
        "time": 60,
        "trees_count": 5
    },
    "medium": {
        "name": "СРЕДНИЙ",
        "cam_w": 220,
        "cam_h": 165,
        "zone_r": 50,
        "time": 40,
        "trees_count": 7
    },
    "hard": {
        "name": "СЛОЖНЫЙ",
        "cam_w": 160,
        "cam_h": 120,
        "zone_r": 36,
        "time": 20,
        "trees_count": 9
    },

    "extreme": {
        "name": "ЭКСТРЕМАЛЬНЫЙ",
        "cam_w": 160,
        "cam_h": 120,
        "zone_r": 36,
        "time": 30,
        "trees_count": 9
    }
}


class TacticalForestGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Тактическая съёмка: Лесной полигон")
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#253621")
        self.canvas.pack()

        self.keys = set()
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)

        self.state = "MENU"  # MENU, PLAYING, GAMEOVER
        self.paused_from_game = False
        self.resume_timer = 0.0


        self.current_diff = "medium"

        self.soldiers = []
        self.fallen_trees = []
        self.standing_trees = []
        self.grass_tufts = []
        self.targets = []
        self.target_zone = {"x": 750, "y": 340, "r": 50}
        self.camera = {"x": 150, "y": 240, "w": 220, "h": 165, "speed": 6.5}
        self.commander = {"x": 90, "y": HEIGHT // 2, "speed": 2.8}

        self.update()

    def start_game(self, diff_key):
        self.current_diff = diff_key
        cfg = DIFFICULTIES[diff_key]

        self.score = 0
        self.time_left = float(cfg["time"])
        self.victory = False
        self.state = "PLAYING"

        self.paused_from_game = False
        self.resume_timer = 0.0


        self.shoot_timer = 0
        self.dead_soldiers = 0
        self.tracers = []  # Визуальные линии выстрелов


        self.soldiers = []
        self.fallen_trees = []
        self.standing_trees = []
        self.grass_tufts = []
        self.targets = []

        self.target_zone = {"x": 750, "y": 340, "r": cfg["zone_r"]}
        self.camera = {
            "x": 140,
            "y": 230,
            "w": cfg["cam_w"],
            "h": cfg["cam_h"],
            "speed": 6.5
        }

        self.speech_timer = 0
        self.current_speech = "Снимай меня на камеру!"
        self.phrases = [
            "Снимай меня на камеру!",
            # "Держи меня в кадре!",
            # "Осторожно, поваленные деревья!",
            # "Веди их на зелёную точку!",
            # "Отлично, пусть ложатся в траву!",
            # "Снимай, как я командую в лесу!"
        ]

        self.generate_forest(cfg["trees_count"])
        self.init_entities()
        self.spawn_target_zone()
        self.select_next_squad()

    def generate_forest(self, fallen_count):
        # Декоративные пучки травы и мха на земле
        for _ in range(90):
            self.grass_tufts.append({
                "x": random.randint(20, WIDTH - 20),
                "y": random.randint(50, HEIGHT - 20),
                "color": random.choice(["#2f4729", "#1d2c19", "#375230"])
            })

                # Поваленные деревья (препятствия) с проверкой проходимости карты
        while True:
            self.fallen_trees = []
            attempts = 0
            while len(self.fallen_trees) < fallen_count and attempts < 200:
                attempts += 1
                horizontal = random.choice([True, False])
                if horizontal:
                    w = random.randint(105, 165)
                    h = 26
                else:
                    w = 26
                    h = random.randint(105, 155)

                x = random.randint(230, WIDTH - 140 - w)
                y = random.randint(75, HEIGHT - 45 - h)

                overlap = False
                for t in self.fallen_trees:
                    if (x < t["x"] + t["w"] + 40 and x + w + 40 > t["x"] and
                            y < t["y"] + t["h"] + 40 and y + h + 40 > t["y"]):
                        overlap = True
                        break

                if not overlap:
                    self.fallen_trees.append({
                        "x": x,
                        "y": y,
                        "w": w,
                        "h": h,
                        "horizontal": horizontal,
                        "branch_offset": random.randint(25, max(30, (w if horizontal else h) - 30))
                    })

            # Живые ёлки и деревья (теперь тоже препятствия)
            self.standing_trees = []
            for _ in range(18):
                tx = random.randint(30, WIDTH - 30)
                ty = random.randint(60, HEIGHT - 30)
                # Оставляем свободным старт слева и просеку с мишенями справа
                if (tx < 220 and 80 < ty < HEIGHT - 60) or tx > WIDTH - 110:
                    continue
                self.standing_trees.append({
                    "x": tx,
                    "y": ty,
                    "r": random.randint(24, 38),
                    "shade": random.choice(["#172914", "#1d3319", "#132411"])
                })

            if self.is_map_passable():
                break


        # Учебные мишени на лесной просеке справа
        for ty in [130, 340, 550]:
            self.targets.append({"x": WIDTH - 60, "y": ty})

    def init_entities(self):
        count = random.randint(6, 10)
        for _ in range(count):
            self.soldiers.append({
                "x": random.randint(65, 175),
                "y": random.randint(100, HEIGHT - 80),
                "selected": False,
                "prone": False,
                "hp": 5,
                "alive": True,
                "speed": 4.2
            })


        self.commander = {
            "x": 85,
            "y": HEIGHT // 2,
            "speed": 2.8
        }

    def spawn_target_zone(self):
        zr = self.target_zone["r"]
        for _ in range(300):
            zx = random.randint(320, WIDTH - 95 - zr)
            zy = random.randint(80 + zr, HEIGHT - 40 - zr)
            if not self.tree_circle_collision(zx, zy, zr + 15):
                self.target_zone["x"] = zx
                self.target_zone["y"] = zy
                return

    def select_next_squad(self):
        available = [s for s in self.soldiers if not s["prone"] and s["alive"]]
        if not available:
            # Если выживших не осталось — поражение, иначе победа
            alive_total = sum(1 for s in self.soldiers if s["alive"])
            self.victory = alive_total > 0
            self.state = "GAMEOVER"
            return

        for s in self.soldiers:
            s["selected"] = False

        group_size = min(random.randint(2, 3), len(available))
        chosen = random.sample(available, group_size)
        for s in chosen:
            s["selected"] = True


    def on_key_press(self, event):
        key = event.keysym.lower()
        self.keys.add(key)

        if key == "escape":
            if self.state in ("PLAYING", "COUNTDOWN"):
                self.paused_from_game = True
                self.keys.clear()
                self.state = "MENU"
                return
            elif self.state == "MENU" and self.paused_from_game:
                self.paused_from_game = False
                self.resume_timer = 3.0
                self.state = "COUNTDOWN"
                return

        if self.state == "MENU":
            if key == "1":
                self.start_game("easy")
            elif key == "2":
                self.start_game("medium")
            elif key == "3":
                self.start_game("hard")
            elif key == "4":
                self.start_game("extreme")



        elif self.state == "GAMEOVER":
            if key == "r" or key == "к":
                self.start_game(self.current_diff)
            elif key == "m" or key == "ь":
                self.state = "MENU"

    def on_key_release(self, event):
        self.keys.discard(event.keysym.lower())

    def tree_circle_collision(self, cx, cy, radius):
        # 1. Проверка поваленных деревьев (прямоугольники)
        for tree in self.fallen_trees:
            closest_x = max(tree["x"], min(cx, tree["x"] + tree["w"]))
            closest_y = max(tree["y"], min(cy, tree["y"] + tree["h"]))
            dist = math.hypot(cx - closest_x, cy - closest_y)
            if dist < radius:
                return True

        # 2. Проверка живых круглых деревьев (окружности)
        for st in self.standing_trees:
            trunk_r = st["r"] * 0.55
            if math.hypot(cx - st["x"], cy - st["y"]) < radius + trunk_r:
                return True

        return False

    def is_map_passable(self):
        step = 20
        cols = WIDTH // step
        rows = HEIGHT // step
        visited = set()
        queue = deque([(5, rows // 2)])  # Стартовая точка слева (x=100, y=центр)
        visited.add((5, rows // 2))

        while queue:
            cx, cy = queue.popleft()
            for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nx, ny = cx + dx, cy + dy
                if 1 <= nx < cols - 1 and 3 <= ny < rows - 1 and (nx, ny) not in visited:
                    px, py = nx * step, ny * step
                    if not self.tree_circle_collision(px, py, 16):
                        visited.add((nx, ny))
                        queue.append((nx, ny))

        # Проверяем, что доступны минимум 85% всех свободных клеток карты (нет запертых зон)
        free_cells = sum(
            1 for x in range(1, cols - 1) for y in range(3, rows - 1)
            if not self.tree_circle_collision(x * step, y * step, 16)
        )
        return len(visited) >= free_cells * 0.85


    def update(self):
        if self.state == "COUNTDOWN":
            self.resume_timer -= 1 / FPS
            if self.resume_timer <= 0:
                self.resume_timer = 0
                self.state = "PLAYING"


        if self.state == "PLAYING":
            # 1. Таймер раунда
            self.time_left -= 1 / FPS
            if self.time_left <= 0:
                self.time_left = 0
                self.state = "GAMEOVER"

            # 2. Реплики командира
            self.speech_timer += 1
            if self.speech_timer > 180:
                self.speech_timer = 0
                self.current_speech = random.choice(self.phrases)

            # 3. Движение выбранной группы бойцов на СТРЕЛОЧКИ (инверсия на extreme)
            dx_s, dy_s = 0, 0
            if "left" in self.keys: dx_s -= 1
            if "right" in self.keys: dx_s += 1
            if "up" in self.keys: dy_s -= 1
            if "down" in self.keys: dy_s += 1

            if self.current_diff == "extreme":
                dx_s, dy_s = -dx_s, -dy_s

            if dx_s != 0 and dy_s != 0:
                dx_s *= 0.7071
                dy_s *= 0.7071

            selected_group = [s for s in self.soldiers if s["selected"] and s["alive"]]
            for s in selected_group:
                new_x = max(25, min(WIDTH - 25, s["x"] + dx_s * s["speed"]))
                new_y = max(55, min(HEIGHT - 25, s["y"] + dy_s * s["speed"]))

                if not self.tree_circle_collision(new_x, s["y"], 14):
                    s["x"] = new_x
                if not self.tree_circle_collision(s["x"], new_y, 14):
                    s["y"] = new_y

            # 4. Проверка: каждый боец ложится сразу, как только доходит до точки сбора
            if selected_group:
                zr = self.target_zone["r"]
                for s in selected_group:
                    if math.hypot(s["x"] - self.target_zone["x"], s["y"] - self.target_zone["y"]) <= zr:
                        s["prone"] = True
                        s["selected"] = False
                        angle = random.uniform(0, math.pi * 2)
                        spread = random.uniform(10, max(12, zr * 0.5))
                        s["x"] = self.target_zone["x"] + math.cos(angle) * spread
                        s["y"] = self.target_zone["y"] + math.sin(angle) * spread

                # Когда вся группа улеглась — начисляем бонус и меняем точку
                if not any(s["selected"] and s["alive"] for s in self.soldiers):
                    diff_mult = {"easy": 1.0, "medium": 1.5, "hard": 2.0, "extreme": 3.0}[self.current_diff]
                    base_bonus = 250 if self.is_in_camera(self.commander["x"], self.commander["y"]) else 100
                    self.score += int(base_bonus * diff_mult)

                    self.speech_timer = 0
                    self.spawn_target_zone()
                    self.select_next_squad()

            # 5. Движение камеры на WASD (инверсия на extreme)
            dx_c, dy_c = 0, 0
            if "a" in self.keys or "ф" in self.keys: dx_c -= 1
            if "d" in self.keys or "в" in self.keys: dx_c += 1
            if "w" in self.keys or "ц" in self.keys: dy_c -= 1
            if "s" in self.keys or "ы" in self.keys: dy_c += 1

            if self.current_diff == "extreme":
                dx_c, dy_c = -dx_c, -dy_c

            self.camera["x"] = max(0, min(WIDTH - self.camera["w"], self.camera["x"] + dx_c * self.camera["speed"]))
            self.camera["y"] = max(40, min(HEIGHT - self.camera["h"], self.camera["y"] + dy_c * self.camera["speed"]))

            # 6. Командир следует за активными бойцами
            active_targets = [s for s in self.soldiers if s["selected"]] or [s for s in self.soldiers if not s["prone"]]
            if active_targets:
                avg_x = sum(s["x"] for s in active_targets) / len(active_targets)
                avg_y = sum(s["y"] for s in active_targets) / len(active_targets)

                dist_x = avg_x - self.commander["x"]
                dist_y = avg_y - self.commander["y"]
                dist = math.hypot(dist_x, dist_y)

                if dist > 75:
                    step_x = (dist_x / dist) * self.commander["speed"]
                    step_y = (dist_y / dist) * self.commander["speed"]
                    if not self.tree_circle_collision(self.commander["x"] + step_x, self.commander["y"], 14):
                        self.commander["x"] += step_x
                    if not self.tree_circle_collision(self.commander["x"], self.commander["y"] + step_y, 14):
                        self.commander["y"] += step_y

            # 7. Очки за съёмку командира (реже, чем каждый кадр)
            if self.is_in_camera(self.commander["x"], self.commander["y"]):
                if int(self.time_left * FPS) % 4 == 0:
                    self.score += 1

            # 8. Стрельба командира на ЭКСТРЕМАЛЬНОМ уровне, если он вне кадра
            self.tracers = [t for t in self.tracers if t["ttl"] > 0]
            for t in self.tracers:
                t["ttl"] -= 1

            if self.current_diff == "extreme":
                if not self.is_in_camera(self.commander["x"], self.commander["y"]):
                    self.shoot_timer += 1
                    if self.shoot_timer >= FPS:  # Раз в 1 секунду
                        self.shoot_timer = 0
                        prone_living = [s for s in self.soldiers if s["alive"] and s["prone"]]
                        standing_living = [s for s in self.soldiers if s["alive"] and not s["prone"]]
                        targets = prone_living if prone_living else standing_living

                        if targets:
                            victim = random.choice(targets)

                            victim["hp"] -= 1
                            self.tracers.append({
                                "x1": self.commander["x"], "y1": self.commander["y"],
                                "x2": victim["x"], "y2": victim["y"], "ttl": 8
                            })
                            if victim["hp"] <= 0:
                                victim["alive"] = False
                                victim["selected"] = False
                                self.dead_soldiers += 1
                                # Если погиб последний выбранный боец — вызываем следующий отряд
                                if not any(s["selected"] and s["alive"] for s in self.soldiers):
                                    self.select_next_squad()
                else:
                    self.shoot_timer = 0


        self.draw()
        self.root.after(1000 // FPS, self.update)

    def draw_fallen_tree(self, tree):
        x, y, w, h = tree["x"], tree["y"], tree["w"], tree["h"]
        off = tree["branch_offset"]

        # Тень под бревном
        self.canvas.create_rectangle(x + 4, y + 5, x + w + 4, y + h + 5, fill="#162113", outline="")

        # Основной ствол (кора)
        self.canvas.create_rectangle(x, y, x + w, y + h, fill="#5c3d24", outline="#2e1d10", width=2)

        if tree["horizontal"]:
            # Полоски коры вдоль ствола
            self.canvas.create_line(x + 6, y + 7, x + w - 6, y + 7, fill="#3d2716", width=2)
            self.canvas.create_line(x + 10, y + 18, x + w - 10, y + 18, fill="#472e1a", width=2)
            # Светлый спил на правом торце
            self.canvas.create_oval(x + w - 8, y + 2, x + w, y + h - 2, fill="#c99e67", outline="#3d2716")
            # Сломанный сучок сверху
            self.canvas.create_line(x + off, y, x + off - 8, y - 12, fill="#4d321c", width=4)
            self.canvas.create_line(x + off - 8, y - 12, x + off - 15, y - 10, fill="#2e5225", width=3)
        else:
            # Полоски коры вертикально
            self.canvas.create_line(x + 7, y + 6, x + 7, y + h - 6, fill="#3d2716", width=2)
            self.canvas.create_line(x + 18, y + 10, x + 18, y + h - 10, fill="#472e1a", width=2)
            # Светлый спил снизу
            self.canvas.create_oval(x + 2, y + h - 8, x + w - 2, y + h, fill="#c99e67", outline="#3d2716")
            # Сломанный сучок сбоку
            self.canvas.create_line(x + w, y + off, x + w + 12, y + off - 8, fill="#4d321c", width=4)
            self.canvas.create_line(x + w + 12, y + off - 8, x + w + 10, y + off - 15, fill="#2e5225", width=3)

    def draw_standing_tree(self, tree):
        tx, ty, r = tree["x"], tree["y"], tree["r"]
        # Тень дерева
        self.canvas.create_oval(tx - r + 6, ty - r + 8, tx + r + 6, ty + r + 8, fill="#152112", outline="")
        # Нижний ярус хвои
        self.canvas.create_oval(tx - r, ty - r, tx + r, ty + r, fill=tree["shade"], outline="#0f1c0d", width=2)
        # Верхний ярус хвои
        r2 = int(r * 0.65)
        self.canvas.create_oval(tx - r2, ty - r2, tx + r2, ty + r2, fill="#264221", outline="")
        # Верхушка
        r3 = int(r * 0.3)
        self.canvas.create_oval(tx - r3, ty - r3, tx + r3, ty + r3, fill="#32572b", outline="")

    def draw_person(self, x, y, is_commander=False, is_selected=False, is_prone=False, hp=5, is_alive=True):
        if not is_alive:
            self.canvas.create_line(x - 10, y - 10, x + 10, y + 10, fill="#b71c1c", width=3)
            self.canvas.create_line(x + 10, y - 10, x - 10, y + 10, fill="#b71c1c", width=3)
            return

        # Полоска HP на экстремальном уровне (рисуется и для стоящих, и для лежащих)
        if not is_commander and self.current_diff == "extreme":
            bar_w = 24
            hp_w = int(bar_w * (hp / 5))
            offset_y = 14 if is_prone else 28
            self.canvas.create_rectangle(x - bar_w // 2, y - offset_y, x + bar_w // 2, y - offset_y + 4, fill="#330000", outline="")
            self.canvas.create_rectangle(x - bar_w // 2, y - offset_y, x - bar_w // 2 + hp_w, y - offset_y + 4, fill="#ff3333", outline="")

        uniform_color = "#4b5d42" if not is_commander else "#3d4c35"
        vest_color = "#2b3326"

        
        # Полоска HP на экстремальном уровне
        if not is_commander and self.current_diff == "extreme":
            bar_w = 24
            hp_w = int(bar_w * (hp / 5))
            self.canvas.create_rectangle(x - bar_w // 2, y - 28, x + bar_w // 2, y - 24, fill="#330000", outline="")
            self.canvas.create_rectangle(x - bar_w // 2, y - 28, x - bar_w // 2 + hp_w, y - 24, fill="#ff3333", outline="")


        if is_prone:
            # Лежащий боец в траве
            self.canvas.create_rectangle(x - 22, y - 4, x - 8, y + 4, fill="#2e3829", outline="#1e241b")
            self.canvas.create_rectangle(x - 8, y - 6, x + 8, y + 6, fill=uniform_color, outline="#1e241b")
            self.canvas.create_rectangle(x - 5, y - 5, x + 5, y + 5, fill=vest_color, outline="")
            self.canvas.create_oval(x + 8, y - 5, x + 18, y + 5, fill="#364230", outline="#1e241b")
            self.canvas.create_line(x + 15, y + 2, x + 26, y + 2, fill="#1a1a1a", width=3)
            return

        if is_selected:
            self.canvas.create_oval(x - 22, y - 22, x + 22, y + 22, outline="#ffd700", width=3, dash=(4, 2))

        # Ноги
        self.canvas.create_rectangle(x - 8, y + 8, x - 2, y + 20, fill="#2e3829", outline="")
        self.canvas.create_rectangle(x + 2, y + 8, x + 8, y + 20, fill="#2e3829", outline="")
        # Туловище и бронежилет
        self.canvas.create_rectangle(x - 11, y - 8, x + 11, y + 10, fill=uniform_color, outline="#1e241b")
        self.canvas.create_rectangle(x - 8, y - 6, x + 8, y + 6, fill=vest_color, outline="")
        # Голова и тактический шлем
        self.canvas.create_oval(x - 7, y - 20, x + 7, y - 8, fill="#f1c27d", outline="")
        self.canvas.create_arc(x - 8, y - 22, x + 8, y - 10, start=0, extent=180, fill="#364230", outline="")

        # Игрушечный автомат у командира
        if is_commander:
            self.canvas.create_rectangle(x - 2, y - 1, x + 22, y + 3, fill="#1a1a1a", outline="")
            self.canvas.create_polygon(x + 8, y + 3, x + 12, y + 3, x + 14, y + 11, x + 10, y + 11, fill="#262626")
            self.canvas.create_rectangle(x - 8, y - 1, x - 2, y + 4, fill="#2b2b2b", outline="")
            # Оранжевый наконечник игрушечного автомата
            self.canvas.create_rectangle(x + 22, y - 1, x + 26, y + 3, fill="#ff6600", outline="")

    def draw_menu(self):
        self.canvas.delete("all")
        # Лесной фон меню
        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#1e2d1b", outline="")
        for i in range(15):
            rx = (i * 73) % WIDTH
            ry = (i * 119) % HEIGHT
            self.canvas.create_oval(rx - 40, ry - 40, rx + 40, ry + 40, fill="#162413", outline="")

        box_w, box_h = 540, 390
        bx, by = WIDTH // 2 - box_w // 2, HEIGHT // 2 - box_h // 2
        self.canvas.create_rectangle(bx, by, bx + box_w, by + box_h, fill="#141c12", outline="#689f38", width=3)

        self.canvas.create_text(WIDTH // 2, by + 48, text="ТАКТИЧЕСКАЯ СЪЁМКА: ЛЕС", fill="#aed581", font=("Arial", 20, "bold"))
        self.canvas.create_text(WIDTH // 2, by + 85, text="Выбери уровень сложности (нажми клавишу 1, 2, 3 или 4):", fill="#dddddd", font=("Arial", 12))

        options = [
            ("[1] ЛЁГКИЙ", "Большая камера (280x210), широкая цель, 60 сек", "#81c784", by + 140),
            ("[2] СРЕДНИЙ", "Стандартная камера (220x165), средняя цель, 40 сек", "#ffd54f", by + 205),
            ("[3] СЛОЖНЫЙ", "Узкий объектив (160x120), маленькая цель, 20 сек", "#e57373", by + 270),
            ("[4] ЭКСТРЕМАЛЬНЫЙ", "Инверсия, 30 сек, командир стреляет вне кадра!", "#ff1744", by + 335),
        ]

        for title, desc, color, oy in options:
            self.canvas.create_rectangle(bx + 40, oy - 25, bx + box_w - 40, oy + 30, fill="#1f2b1c", outline=color, width=2)
            self.canvas.create_text(bx + 60, oy - 7, anchor="w", text=title, fill=color, font=("Arial", 12, "bold"))
            self.canvas.create_text(bx + 60, oy + 13, anchor="w", text=desc, fill="#cccccc", font=("Arial", 9))

        if self.paused_from_game:
            self.canvas.create_text(WIDTH // 2, by + 415, text="ИГРА НА ПАУЗЕ — нажми [ESC], чтобы продолжить", fill="#ffd54f", font=("Arial", 11, "bold"))
            self.canvas.create_text(WIDTH // 2, by + 438, text="Или выбери уровень [1–4], чтобы начать заново", fill="#999999", font=("Arial", 9))
        else:
            self.canvas.create_text(WIDTH // 2, by + 425, text="Стрелки: вести бойцов  |  WASD: двигать камеру  |  ESC: пауза", fill="#999999", font=("Arial", 10))


    def draw(self):
        if self.state == "MENU":
            self.draw_menu()
            return

        self.canvas.delete("all")

        # Лесная трава и мох на фоне
        for g in self.grass_tufts:
            gx, gy = g["x"], g["y"]
            self.canvas.create_line(gx, gy, gx - 4, gy - 7, fill=g["color"], width=2)
            self.canvas.create_line(gx, gy, gx + 4, gy - 6, fill=g["color"], width=2)
            self.canvas.create_line(gx, gy, gx, gy - 8, fill=g["color"], width=2)

        # Учебные мишени на просеке справа
        for t in self.targets:
            tx, ty = t["x"], t["y"]
            self.canvas.create_oval(tx - 18, ty - 18, tx + 18, ty + 18, fill="#d9d9d9", outline="#222", width=2)
            self.canvas.create_oval(tx - 11, ty - 11, tx + 11, ty + 11, fill="#cc3333", outline="")
            self.canvas.create_oval(tx - 4, ty - 4, tx + 4, ty + 4, fill="white", outline="")

        # Зелёная зона высадки (зависит от сложности)
        if not self.victory:
            zx, zy, zr = self.target_zone["x"], self.target_zone["y"], self.target_zone["r"]
            self.canvas.create_oval(zx - zr, zy - zr, zx + zr, zy + zr, outline="#76ff03", width=3, dash=(6, 4))
            self.canvas.create_text(zx, zy - zr - 12, text="ТОЧКА СБОРА", fill="#b2ff59", font=("Arial", 9, "bold"))

        # Лежащие и погибшие бойцы
        for s in self.soldiers:
            if s["prone"] or not s["alive"]:
                self.draw_person(s["x"], s["y"], is_prone=s["prone"], hp=s["hp"], is_alive=s["alive"])

        # Поваленные деревья (препятствия)
        for tree in self.fallen_trees:
            self.draw_fallen_tree(tree)

        # Стоящие бойцы
        for s in self.soldiers:
            if not s["prone"] and s["alive"]:
                self.draw_person(s["x"], s["y"], is_selected=s["selected"], is_prone=False, hp=s["hp"], is_alive=True)

        # Командир
        cx, cy = self.commander["x"], self.commander["y"]
        self.draw_person(cx, cy, is_commander=True)
        commander_in_frame = self.is_in_camera(cx, cy)

        # Трассеры выстрелов командира
        for t in self.tracers:
            self.canvas.create_line(t["x1"], t["y1"], t["x2"], t["y2"], fill="#ffeb3b", width=2)


        # Кроны высоких деревьев сверху (создают ощущение густого леса)
        for st in self.standing_trees:
            self.draw_standing_tree(st)

        # Облачко речи командира (поверх крон, чтобы всегда читалось)
        text_w = len(self.current_speech) * 6.5 + 20
        self.canvas.create_rectangle(cx - text_w/2, cy - 52, cx + text_w/2, cy - 28, fill="white", outline="black", width=2)
        self.canvas.create_polygon(cx - 5, cy - 28, cx + 5, cy - 28, cx, cy - 22, fill="white", outline="black")
        self.canvas.create_text(cx, cy - 40, text=self.current_speech, fill="black", font=("Arial", 9, "bold"))

        # Рамка камеры (размер зависит от сложности)
        cam_x, cam_y, cam_w, cam_h = self.camera["x"], self.camera["y"], self.camera["w"], self.camera["h"]
        frame_color = "#00ff00" if commander_in_frame else "#ff3333"
        self.canvas.create_rectangle(cam_x, cam_y, cam_x + cam_w, cam_y + cam_h, outline=frame_color, width=3)
        self.canvas.create_oval(cam_x + 10, cam_y + 10, cam_x + 20, cam_y + 20, fill="red", outline="")
        self.canvas.create_text(cam_x + 38, cam_y + 15, text="REC", fill="white", font=("Arial", 10, "bold"))

        # Верхняя панель интерфейса
        self.canvas.create_rectangle(0, 0, WIDTH, 40, fill="#141c12", outline="")
        prone_count = sum(1 for s in self.soldiers if s["prone"] and s["alive"])
        total_count = sum(1 for s in self.soldiers if s["alive"])

        diff_name = DIFFICULTIES[self.current_diff]["name"]

        self.canvas.create_text(
            15, 20, anchor="w",
            text=f"[{diff_name}]  Очки: {self.score}  |  Время: {int(self.time_left)}с  |  Легли: {prone_count}/{total_count}",
            fill="#ffd700", font=("Arial", 11, "bold")
        )

        status = "КОМАНДИР В КАДРЕ (+очки)" if commander_in_frame else "СНИМАЙ КОМАНДИРА!"
        status_color = "#55ff55" if commander_in_frame else "#ff5555"
        self.canvas.create_text(WIDTH - 15, 20, anchor="e", text=status, fill=status_color, font=("Arial", 11, "bold"))

        # Экран обратного отсчёта после снятия с паузы
        if self.state == "COUNTDOWN":
            count_num = math.ceil(self.resume_timer)
            self.canvas.create_rectangle(WIDTH//2 - 140, HEIGHT//2 - 80, WIDTH//2 + 140, HEIGHT//2 + 80,
                                         fill="#141c12", outline="#76ff03", width=3)
            self.canvas.create_text(WIDTH//2, HEIGHT//2 - 42, text="ПРИГОТОВЬТЕСЬ", fill="#aed581", font=("Arial", 12, "bold"))
            self.canvas.create_text(WIDTH//2, HEIGHT//2 + 12, text=str(count_num), fill="#ffd700", font=("Arial", 44, "bold"))

        # Экран завершения раунда

        if self.state == "GAMEOVER":
            self.canvas.create_rectangle(WIDTH//2 - 250, HEIGHT//2 - 100, WIDTH//2 + 250, HEIGHT//2 + 100,
                                         fill="#141c12", outline="#ffd700", width=3)
            title = "ВЕСЬ ОТРЯД НА ПОЗИЦИИ!" if self.victory else "ВРЕМЯ ВЫШЛО!"
            title_color = "#55ff55" if self.victory else "#ff5555"

            penalty = self.dead_soldiers * 500
            if self.victory:
                max_time = DIFFICULTIES[self.current_diff]["time"]
                time_ratio = self.time_left / max_time
                time_mult = round(1.0 + time_ratio * 1.5, 2)
                final_score = int(self.score * time_mult) - penalty
                score_text = f"Счёт: {final_score} (бонус x{time_mult}, потери: -{penalty})"
            else:
                final_score = self.score - penalty
                score_text = f"Итоговый счёт: {final_score} (потери: -{penalty})"

            self.canvas.create_text(WIDTH//2, HEIGHT//2 - 55, text=title, fill=title_color, font=("Arial", 18, "bold"))
            self.canvas.create_text(WIDTH//2, HEIGHT//2 - 10, text=score_text, fill="white", font=("Arial", 13))

            self.canvas.create_text(WIDTH//2, HEIGHT//2 + 35, text="[R] — Играть снова на этой сложности", fill="#aed581", font=("Arial", 11, "bold"))
            self.canvas.create_text(WIDTH//2, HEIGHT//2 + 65, text="[M] — Вернуться в меню выбора сложности", fill="#cccccc", font=("Arial", 10))

    def is_in_camera(self, x, y):
        return (self.camera["x"] <= x <= self.camera["x"] + self.camera["w"] and
                self.camera["y"] <= y <= self.camera["y"] + self.camera["h"])


if __name__ == "__main__":
    root = tk.Tk()
    game = TacticalForestGame(root)
    root.mainloop()
