# -*- coding: utf-8 -*-
"""霓虹贪吃蛇 · Neon Snake

黑底、蓝墙、黄蛇、红点，致敬像素街机。
运行：python main.py（Python 3.10+，只用标准库）
"""

import json
import os
import random
import time
import tkinter as tk

from ai import AI

COLS, ROWS = 24, 18          # 棋盘格数（含四周外墙）
CELL = 28                    # 单格像素
TOP, BOTTOM = 66, 46         # 顶部计分条、底部提示条

BG = "#05060a"
WALL = "#2e5cff"
WALL_EDGE = "#0b1642"
WALL_HI = "#7d97ff"
TEXT = "#e8ecff"
DIM = "#7b83a6"
YELLOW = "#ffd83d"
RED = "#ff3b30"

FONT_NUM = ("Consolas", 22, "bold")
FONT_NUM_S = ("Consolas", 15, "bold")
FONT_CN = ("Microsoft YaHei UI", 10)
FONT_CN_S = ("Microsoft YaHei UI", 9)
FONT_TITLE = ("Microsoft YaHei UI", 28, "bold")

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0),
        "w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}


class Game:
    def __init__(self, root):
        self.root = root
        self.ai = AI(DATA)
        self.w = COLS * CELL
        self.h = ROWS * CELL + TOP + BOTTOM
        root.title("霓虹贪吃蛇 · Neon Snake")
        root.configure(bg=BG)
        root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=self.w, height=self.h,
                                bg=BG, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.canvas.bind_all("<Key>", self.on_key)

        self.skins = self.ai.skins()
        self.skin_index = 0
        self.skin = self.skins[0]
        self.best = self.load_best()
        self.job = None          # 游戏节奏定时器
        self.over_job = None     # 结束闪红延时
        self.toast_job = None    # 成就条消失定时器

        self.draw_frame()
        self.new_game()

    # ---------- 存档 ----------
    def load_best(self):
        try:
            with open(os.path.join(DATA, "best.json"), encoding="utf-8") as f:
                return int(json.load(f).get("best", 0))
        except (OSError, ValueError, TypeError):
            return 0

    def save_best(self):
        if self.score <= self.best:
            return
        self.best = self.score
        try:
            with open(os.path.join(DATA, "best.json"), "w", encoding="utf-8") as f:
                json.dump({"best": self.best}, f)
        except OSError:
            pass  # 只读目录下也不影响本局游戏

    # ---------- 局面 ----------
    def new_game(self):
        self.cancel()
        if self.over_job:
            self.root.after_cancel(self.over_job)
            self.over_job = None
        self.canvas.delete("crash")
        self.hide_toast()
        self.state = "ready"
        cx, cy = COLS // 2, ROWS // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.dir = (1, 0)
        self.next_dir = None
        self.score = 0
        self.delay = 130
        self.food = self.spawn_food()
        self.unlocked = set()
        self.draw()
        self.canvas.delete("dyn")   # 开始界面只留空场，避免食物从面板边缘探出来
        self.overlay_ready()

    def spawn_food(self):
        free = [(x, y)
                for x in range(1, COLS - 1)
                for y in range(1, ROWS - 1)
                if (x, y) not in self.snake]
        return random.choice(free) if free else (1, 1)

    def next_achievement(self):
        for item in self.ai.achievements():
            if item["score"] > self.score:
                return item
        return None

    # ---------- 节奏 ----------
    def schedule(self):
        self.cancel()
        self.job = self.root.after(self.delay, self.tick)

    def cancel(self):
        if self.job is not None:
            try:
                self.root.after_cancel(self.job)
            except tk.TclError:
                pass
            self.job = None

    def start(self):
        if self.state != "ready":
            return
        self.state = "playing"
        self.hide_overlay()
        self.schedule()

    def pause(self):
        if self.state != "playing":
            return
        self.cancel()
        self.state = "paused"
        self.draw()
        self.overlay("已暂停", "PAUSED", ["空格 继续", "R 重新开始"])

    def resume(self):
        if self.state != "paused":
            return
        self.state = "playing"
        self.hide_overlay()
        self.schedule()

    # ---------- 输入 ----------
    def on_key(self, event):
        key = event.keysym.lower()
        if key == "r":
            self.new_game()
            return
        if key == "t":
            self.cycle_skin()
            return
        if key in ("space", "return", "p"):
            if self.state == "ready":
                self.start()
            elif self.state == "playing":
                self.pause()
            elif self.state == "paused":
                self.resume()
            elif self.state == "over":
                self.new_game()
            return
        d = DIRS.get(key)
        if d is None:
            return
        if self.state == "ready":
            self.start()
        if self.state != "playing":
            return
        queued = self.next_dir or self.dir
        if d == queued or d == (-queued[0], -queued[1]):
            return
        if d == (-self.dir[0], -self.dir[1]):
            return
        self.next_dir = d

    def cycle_skin(self):
        self.skin_index = (self.skin_index + 1) % len(self.skins)
        self.skin = self.skins[self.skin_index]
        self.draw()
        if self.state == "ready":
            self.canvas.delete("dyn")
            self.overlay_ready()
        elif self.state == "playing":
            self.toast("皮肤 · %s（%d/%d）" % (self.skin["name"], self.skin_index + 1, len(self.skins)))

    # ---------- 一个节拍 ----------
    def tick(self):
        self.job = None
        if self.state != "playing":
            return
        if self.next_dir:
            self.dir = self.next_dir
            self.next_dir = None

        hx, hy = self.snake[0]
        head = (hx + self.dir[0], hy + self.dir[1])
        if self.hit_wall(head) or head in self.snake[:-1]:
            self.game_over(head)
            return

        self.snake.insert(0, head)
        if head == self.food:
            self.eat()
            self.food = self.spawn_food()
        else:
            self.snake.pop()
        self.draw()
        self.schedule()

    def hit_wall(self, cell):
        x, y = cell
        return x <= 0 or x >= COLS - 1 or y <= 0 or y >= ROWS - 1

    def eat(self):
        self.score += 10
        self.delay = max(72, self.delay - 3)
        for item in self.ai.achievements():
            if self.score >= item["score"] and item["score"] not in self.unlocked:
                self.unlocked.add(item["score"])
                self.toast("成就解锁 · %s  %s" % (item["name"], item["text"]))
                break

    def game_over(self, head):
        self.cancel()
        self.state = "over"
        self.save_best()
        self.update_hud()
        self.hide_toast()
        self.draw_crash(head)
        self.over_job = self.root.after(220, self.finish_over)

    def finish_over(self):
        self.over_job = None
        if self.state != "over":
            return
        self.canvas.delete("crash")
        lines = ["得分 %d    最高 %d" % (self.score, self.best),
                 "AI 提示 · " + self.ai.tip(),
                 ""]
        if self.score and self.score >= self.best:
            lines.insert(0, "新纪录 · %d 分" % self.score)
        lines.append("空格 / R 再来一局")
        self.overlay("游戏结束", "GAME OVER", lines, accent=RED)

    # ---------- 绘制 ----------
    def draw_frame(self):
        c = self.canvas
        c.delete("all")
        c.create_text(20, 16, text="得分", anchor="w", fill=DIM, font=FONT_CN_S, tags="static")
        self.score_item = c.create_text(20, 40, text="0", anchor="w", fill=YELLOW,
                                        font=FONT_NUM, tags="static")
        c.create_text(168, 16, text="最高", anchor="w", fill=DIM, font=FONT_CN_S, tags="static")
        self.best_item = c.create_text(168, 40, text=str(self.best), anchor="w",
                                       fill="#aeb6d8", font=FONT_NUM_S, tags="static")
        self.next_item = c.create_text(self.w / 2 + 30, 40, text="", fill=DIM,
                                       font=FONT_CN_S, tags="static")
        self.skin_item = c.create_text(self.w - 20, 26, text="", anchor="e", fill=TEXT,
                                       font=FONT_CN, tags="static")
        c.create_text(self.w - 20, 48, text="T 切换皮肤", anchor="e", fill=DIM,
                      font=FONT_CN_S, tags="static")
        c.create_text(self.w / 2, self.h - 22,
                      text="方向键 / WASD 转向 · 空格 暂停 · R 重开 · T 换肤",
                      fill=DIM, font=FONT_CN_S, tags="static")
        for x in range(COLS):
            self.draw_block(x, 0, "static", wall=True)
            self.draw_block(x, ROWS - 1, "static", wall=True)
        for y in range(1, ROWS - 1):
            self.draw_block(0, y, "static", wall=True)
            self.draw_block(COLS - 1, y, "static", wall=True)

    def draw_block(self, x, y, tag, wall=False, color=None, edge=None):
        c = self.canvas
        x0, y0 = x * CELL + 3, TOP + y * CELL + 3
        x1, y1 = x0 + CELL - 6, y0 + CELL - 6
        c.create_rectangle(x0, y0, x1, y1,
                           fill=color or WALL,
                           outline=edge or (WALL_EDGE if wall else ""),
                           width=2 if wall else 1,
                           tags=tag)
        if wall:
            c.create_line(x0 + 1, y0 + 1, x1 - 1, y0 + 1, fill=WALL_HI, tags=tag)

    def draw(self):
        self.canvas.delete("dyn")
        self.draw_food()
        self.draw_snake()
        self.update_hud()

    def draw_food(self):
        x, y = self.food
        pad = 4 + int(time.time() * 4) % 2
        x0, y0 = x * CELL + pad, TOP + y * CELL + pad
        x1, y1 = x0 + CELL - pad * 2, y0 + CELL - pad * 2
        self.canvas.create_rectangle(x0, y0, x1, y1, fill=RED, outline="#8e1712",
                                     width=2, tags="dyn")
        self.canvas.create_rectangle(x0 + 5, y0 + 5, x1 - 5, y1 - 5,
                                     fill="#ff8a80", width=0, tags="dyn")

    def draw_snake(self):
        for i, (x, y) in enumerate(self.snake):
            if i == 0:
                self.draw_head(x, y)
            else:
                self.draw_block(x, y, "dyn", color=self.skin["body"], edge=self.skin["shade"])

    def draw_head(self, x, y):
        c = self.canvas
        x0, y0 = x * CELL + 3, TOP + y * CELL + 3
        x1, y1 = x0 + CELL - 6, y0 + CELL - 6
        c.create_rectangle(x0, y0, x1, y1, fill=self.skin["head"],
                           outline=self.skin["shade"], width=2, tags="dyn")
        dx, dy = self.dir
        if dx == 1:
            eyes = [(x1 - 9, y0 + 6), (x1 - 9, y1 - 10)]
        elif dx == -1:
            eyes = [(x0 + 5, y0 + 6), (x0 + 5, y1 - 10)]
        elif dy == -1:
            eyes = [(x0 + 6, y0 + 5), (x1 - 10, y0 + 5)]
        else:
            eyes = [(x0 + 6, y1 - 9), (x1 - 10, y1 - 9)]
        for ex, ey in eyes:
            c.create_rectangle(ex, ey, ex + 5, ey + 5, fill="#ffffff", width=0, tags="dyn")

    def draw_crash(self, head):
        self.canvas.delete("crash")
        x, y = head
        x0, y0 = x * CELL + 2, TOP + y * CELL + 2
        self.canvas.create_rectangle(x0, y0, x0 + CELL - 4, y0 + CELL - 4,
                                     fill=RED, outline="#ffb3ae", width=2, tags="crash")

    def update_hud(self):
        c = self.canvas
        c.itemconfig(self.score_item, text=str(self.score))
        c.itemconfig(self.best_item, text=str(self.best))
        c.itemconfig(self.skin_item, text="皮肤 · " + self.skin["name"])
        nxt = self.next_achievement()
        c.itemconfig(self.next_item, text="下一成就 %d 分" % nxt["score"] if nxt else "成就全收集")

    # ---------- 覆盖层 ----------
    def overlay_ready(self):
        self.overlay(
            "霓虹贪吃蛇", "N E O N   S N A K E",
            ["方向键 / WASD 转向，空格 开始",
             "R 重开 · T 换肤 · 空格 暂停",
             "",
             "皮肤 · %s    最高分 %d" % (self.skin["name"], self.best),
             "AI 提示 · " + self.ai.tip()],
            accent=YELLOW)

    def overlay(self, title, sub, lines, accent=TEXT):
        c = self.canvas
        c.delete("overlay")
        self.hide_toast()
        c.create_rectangle(0, TOP, self.w, TOP + ROWS * CELL, fill=BG, stipple="gray50",
                           width=0, tags="overlay")
        x = self.w / 2
        top = TOP + 96
        bottom = TOP + ROWS * CELL - 86
        c.create_rectangle(56, top, self.w - 56, bottom, fill="#070a12",
                           outline=WALL, width=2, tags="overlay")
        c.create_text(x, top + 44, text=title, fill=accent, font=FONT_TITLE, tags="overlay")
        c.create_text(x, top + 82, text=sub, fill=DIM, font=("Consolas", 10, "bold"),
                      tags="overlay")
        y = top + 124
        for line in lines:
            c.create_text(x, y, text=line, fill=TEXT if line else DIM, font=FONT_CN,
                          width=380, justify="center", tags="overlay")
            y += 30

    def hide_overlay(self):
        self.canvas.delete("overlay")

    def toast(self, text):
        c = self.canvas
        self.hide_toast()
        x, y = self.w / 2, TOP + ROWS * CELL - 60
        c.create_rectangle(x - 272, y - 22, x + 272, y + 22, fill="#0b1020",
                           outline=WALL, width=1, tags="toast")
        c.create_text(x, y, text=text, fill=TEXT, font=FONT_CN, width=520,
                      justify="center", tags="toast")
        self.toast_job = self.root.after(2600, self.hide_toast)

    def hide_toast(self):
        if self.toast_job:
            try:
                self.root.after_cancel(self.toast_job)
            except tk.TclError:
                pass
            self.toast_job = None
        self.canvas.delete("toast")


def enable_dpi():
    """Windows 高分屏下保持像素清晰。"""
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def center(root):
    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_width()) // 2
    y = (root.winfo_screenheight() - root.winfo_height()) // 2 - 20
    root.geometry("+%d+%d" % (x, y))


def main():
    enable_dpi()
    root = tk.Tk()
    Game(root)
    center(root)
    root.mainloop()


if __name__ == "__main__":
    main()
