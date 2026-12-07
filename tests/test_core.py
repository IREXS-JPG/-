# -*- coding: utf-8 -*-
"""核心规则测试：python -m unittest discover -s tests -v

需要桌面环境（tkinter 窗口会短暂出现，测试时会被隐藏）。
"""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import tkinter as tk
import main


class FakeKey:
    def __init__(self, keysym):
        self.keysym = keysym


class SnakeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()
        cls.game = main.Game(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.game.cancel()
        cls.root.destroy()

    def setUp(self):
        self.game.new_game()
        self.game.start()
        self.game.cancel()

    def tick(self):
        self.game.cancel()
        self.game.tick()
        self.root.update()

    def test_wall_kills(self):
        self.game.snake = [(1, 5), (2, 5), (3, 5)]
        self.game.dir = (-1, 0)
        self.game.next_dir = None
        self.tick()
        self.assertEqual(self.game.state, "over")
        self.assertTrue(self.game.canvas.find_withtag("crash"))

    def test_eat_scores_and_grows(self):
        head = self.game.snake[0]
        self.game.food = (head[0] + 1, head[1])
        before = len(self.game.snake)
        self.tick()
        self.assertEqual(self.game.score, 10)
        self.assertEqual(len(self.game.snake), before + 1)
        self.assertNotIn(self.game.food, self.game.snake)

    def test_reverse_is_ignored(self):
        self.game.on_key(FakeKey("Left"))
        self.assertIsNone(self.game.next_dir)
        self.game.on_key(FakeKey("Up"))
        self.assertEqual(self.game.next_dir, (0, -1))
        self.game.on_key(FakeKey("Down"))
        self.assertEqual(self.game.next_dir, (0, -1))

    def test_achievement_unlocks_once(self):
        self.game.score = 20
        head = self.game.snake[0]
        self.game.food = (head[0] + 1, head[1])
        self.tick()
        self.assertIn(30, self.game.unlocked)
        self.assertEqual(self.game.score, 30)
        self.assertTrue(self.game.canvas.find_withtag("toast"))

    def test_food_never_spawns_on_snake(self):
        self.game.snake = [(x, y) for x in range(1, 20) for y in range(1, 6)]
        for _ in range(300):
            self.assertNotIn(self.game.spawn_food(), self.game.snake)

    def test_restart_resets(self):
        self.game.score = 120
        self.game.new_game()
        self.assertEqual(self.game.state, "ready")
        self.assertEqual(self.game.score, 0)
        self.assertEqual(len(self.game.snake), 3)
        self.assertFalse(self.game.canvas.find_withtag("toast"))


if __name__ == "__main__":
    unittest.main()
