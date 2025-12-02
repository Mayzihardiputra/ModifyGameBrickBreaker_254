import tkinter as tk
import random
import time

class GameObject(object):
    def __init__(self, canvas, item):
        self.canvas = canvas
        self.item = item

    def get_position(self):
        return self.canvas.coords(self.item)

    def move(self, x, y):
        self.canvas.move(self.item, x, y)

    def delete(self):
        self.canvas.delete(self.item)


class Ball(GameObject):
    def __init__(self, canvas, x, y):
        self.radius = 10
        self.direction = [1, -1]
        self.speed = 280  # pixels per second

        item = canvas.create_oval(
            x - self.radius, y - self.radius,
            x + self.radius, y + self.radius,
            fill="#D4FF00", outline="#FFFF00", width=2
        )
        super().__init__(canvas, item)

    def update(self, dt):
        coords = self.get_position()
        width = self.canvas.winfo_width()

        if coords[0] <= 0 or coords[2] >= width:
            self.direction[0] *= -1
        if coords[1] <= 0:
            self.direction[1] *= -1

        x = self.direction[0] * self.speed * dt
        y = self.direction[1] * self.speed * dt
        self.move(x, y)

    def collide(self, game_objects):
        coords = self.get_position()
        x = (coords[0] + coords[2]) * 0.5

        if len(game_objects) > 1:
            self.direction[1] *= -1
        elif len(game_objects) == 1:
            game_object = game_objects[0]
            coords = game_object.get_position()
            if x > coords[2]:
                self.direction[0] = 1
            elif x < coords[0]:
                self.direction[0] = -1
            else:
                self.direction[1] *= -1

        for game_object in game_objects:
            if isinstance(game_object, Brick):
                game_object.hit()


class Paddle(GameObject):
    def __init__(self, canvas, x, y):
        self.width = 80
        self.height = 10
        self.ball = None
        self.move_speed = 420  # pixels per second

        item = canvas.create_rectangle(
            x - self.width/2, y - self.height/2,
            x + self.width/2, y + self.height/2,
            fill="#FFFFFF", outline="#FFFFFF"
        )
        super().__init__(canvas, item)

        self.move_dir = 0

    def set_ball(self, ball):
        self.ball = ball

    def update(self, dt):
        if self.move_dir == 0:
            return
        offset = self.move_dir * self.move_speed * dt
        coords = self.get_position()
        width = self.canvas.winfo_width()
        if coords[0] + offset >= 0 and coords[2] + offset <= width:
            super().move(offset, 0)
            if self.ball is not None:
                self.ball.move(offset, 0)

    def move_left(self, event=None):
        self.move_dir = -1

    def move_right(self, event=None):
        self.move_dir = 1

    def stop(self, event=None):
        self.move_dir = 0


class Brick(GameObject):
    COLORS = {1: "#00FFFF", 2: "#FF00FF", 3: "#00FF9F"}

    def __init__(self, canvas, x, y, hits):
        self.width = 75
        self.height = 20
        self.hits = hits
        color = Brick.COLORS[hits]

        item = canvas.create_rectangle(
            x - self.width/2, y - self.height/2,
            x + self.width/2, y + self.height/2,
            fill=color, outline=color, width=2, tags='brick'
        )
        super().__init__(canvas, item)

    def hit(self):
        self.hits -= 1
        if self.hits == 0:
            self.delete()
        else:
            self.canvas.itemconfig(self.item, fill=Brick.COLORS[self.hits])


class Game(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.lives = 3
        self.width = 610
        self.height = 400

        self.canvas = tk.Canvas(self, width=self.width, height=self.height, bg='black')
        self.canvas.pack()
        self.pack()

        self.draw_neon_background()
        self.draw_neon_buildings()

        self.items = {}
        self.ball = None

        self.paddle = Paddle(self.canvas, self.width/2, 326)
        self.items[self.paddle.item] = self.paddle

        for x in range(5, self.width - 5, 75):
            self.add_brick(x + 37.5, 50, 3)
            self.add_brick(x + 37.5, 70, 2)
            self.add_brick(x + 37.5, 90, 1)

        self.hud = None
        self.setup_game()

        # bind keys
        self.bind_keys()

        self.last_time = time.perf_counter()

    # ====================================================
    # NEON BACKGROUND + BUILDINGS
    # ====================================================
    def draw_neon_background(self):
        for y in range(0, self.height, 40):
            self.canvas.create_line(0, y, self.width, y, fill="#330044", width=2)
        for x in range(0, self.width, 40):
            self.canvas.create_line(x, 0, x, self.height, fill="#330044", width=2)
        self.canvas.create_oval(150, 80, 450, 380, fill='#220044', outline="")

    def draw_neon_buildings(self):
        for i in range(10):
            x = i * 60 + random.randint(-10, 10)
            height = random.randint(80, 200)
            y_top = self.height - height
            color = random.choice(["#00FFFF", "#FF00FF", "#8800FF", "#00FF9F"])
            self.canvas.create_rectangle(
                x, y_top, x+60, self.height,
                fill=color, outline=color, width=3
            )
            for w in range(5):
                for h in range(height // 30):
                    if random.random() > 0.6:
                        continue
                    wx = x + 5 + w * 10
                    wy = y_top + 5 + h * 20
                    self.canvas.create_rectangle(wx, wy, wx+8, wy+14,
                                                 fill="#000000", outline="")

    # ====================================================
    # GAME MANAGEMENT
    # ====================================================
    def setup_game(self):
        self.add_ball()
        self.update_lives_text()
        self.text = self.draw_text(300, 200, 'Press SPACE to start')
        self.canvas.bind('<space>', lambda _: self.start_game())

    def bind_keys(self):
        self.canvas.focus_set()
        self.canvas.bind('<KeyPress-Left>', self.paddle.move_left)
        self.canvas.bind('<KeyPress-Right>', self.paddle.move_right)
        self.canvas.bind('<KeyRelease>', self.paddle.stop)
        self.canvas.bind('r', lambda _: self.reset_game())

    def reset_game(self):
        # glitch flash
        self.canvas.create_rectangle(0, 0, self.width, self.height, fill="#FF00FF", outline="")
        self.canvas.update()
        time.sleep(0.06)
        self.canvas.delete("all")

        # redraw background and buildings
        self.draw_neon_background()
        self.draw_neon_buildings()

        # reset objects
        self.items = {}
        self.lives = 3

        # recreate paddle
        self.paddle = Paddle(self.canvas, self.width / 2, 326)
        self.items[self.paddle.item] = self.paddle

        # recreate bricks
        for x in range(5, self.width - 5, 75):
            self.add_brick(x + 37.5, 50, 3)
            self.add_brick(x + 37.5, 70, 2)
            self.add_brick(x + 37.5, 90, 1)

        self.hud = None
        self.setup_game()

        # rebind keys after reset
        self.bind_keys()

    def add_ball(self):
        if self.ball is not None:
            self.ball.delete()
        paddle_coords = self.paddle.get_position()
        x = (paddle_coords[0] + paddle_coords[2]) * 0.5
        self.ball = Ball(self.canvas, x, 310)
        self.paddle.set_ball(self.ball)

    def add_brick(self, x, y, hits):
        brick = Brick(self.canvas, x, y, hits)
        self.items[brick.item] = brick

    def draw_text(self, x, y, text, size='40'):
        return self.canvas.create_text(
            x, y, text=text,
            font=('Consolas', size, 'bold'),
            fill="#00FFFF"
        )

    def update_lives_text(self):
        text = f"Lives: {self.lives}"
        if self.hud is None:
            self.hud = self.draw_text(80, 20, text, 15)
        else:
            self.canvas.itemconfig(self.hud, text=text)

    # ====================================================
    # GAME LOOP
    # ====================================================
    def start_game(self):
        self.canvas.unbind('<space>')
        self.canvas.delete(self.text)
        self.paddle.ball = None
        self.last_time = time.perf_counter()
        self.game_loop()

    def game_loop(self):
        now = time.perf_counter()
        dt = now - self.last_time
        self.last_time = now
        dt = min(dt, 0.03)

        self.paddle.update(dt)
        self.check_collisions()

        num_bricks = len(self.canvas.find_withtag('brick'))

        if num_bricks == 0:
            self.draw_text(300, 200, 'YOU WIN — CYBERBREAKER!')
            return

        if self.ball.get_position()[3] >= self.height:
            self.lives -= 1
            self.update_lives_text()

            if self.lives < 0:
                self.draw_text(300, 200, 'GAME OVER — PRESS R TO RESTART')
                return
            else:
                self.setup_game()
                return

        self.ball.update(dt)
        self.after(6, self.game_loop)

    def check_collisions(self):
        ball_coords = self.ball.get_position()
        items = self.canvas.find_overlapping(*ball_coords)
        objects = [self.items[x] for x in items if x in self.items]
        self.ball.collide(objects)


# ====================================================
# RUN GAME
# ====================================================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("CYBERPUNK BREAKOUT — ULTRA SMOOTH + RESTART FIX")
    game = Game(root)
    game.mainloop()
