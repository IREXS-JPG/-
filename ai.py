# -*- coding: utf-8 -*-
"""AI 内容装载器：皮肤名、成就文案、游戏提示。

内容由 DeepSeek 预生成，存放在 data/llm_content.json；游戏运行时不联网。
想重新生成，见 tools/ai_refresh.py。
"""

import json
import os
import random

DEFAULT_SKIN = {"name": "琥珀电光", "body": "#ffd83d", "head": "#fff3a6", "shade": "#b88600"}
DEFAULT_TIPS = ["贴着墙走很帅，但墙不会让路。"]


class AI:
    def __init__(self, data_dir):
        self.content = {}
        try:
            with open(os.path.join(data_dir, "llm_content.json"), encoding="utf-8") as f:
                self.content = json.load(f)
        except (OSError, ValueError):
            self.content = {}

    def skins(self):
        skins = [s for s in self.content.get("skins", [])
                 if {"name", "body", "head", "shade"} <= set(s)]
        return skins or [DEFAULT_SKIN]

    def achievements(self):
        items = [a for a in self.content.get("achievements", [])
                 if "score" in a and "name" in a and "text" in a]
        return sorted(items, key=lambda a: a["score"])

    def tip(self):
        tips = self.content.get("tips") or DEFAULT_TIPS
        return random.choice(tips)
