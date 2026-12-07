# -*- coding: utf-8 -*-
"""用大模型 API 重新生成游戏文案（皮肤名 / 成就 / 提示）。

游戏本身离线运行；这个脚本是开发期工具，需要联网和 API Key。

用法（PowerShell）：
    $env:DEEPSEEK_API_KEY = "sk-..."
    python tools/ai_refresh.py --dry-run
    python tools/ai_refresh.py

也兼容 OpenAI 兼容接口：
    $env:SNAKE_API_BASE = "https://api.deepseek.com"
    $env:SNAKE_API_MODEL = "deepseek-chat"
"""

import argparse
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
CONTENT = os.path.join(DATA, "llm_content.json")


def call_model(prompt):
    key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("SNAKE_API_KEY")
    if not key:
        sys.exit("未找到 API Key：请先设置 DEEPSEEK_API_KEY")
    base = os.environ.get("SNAKE_API_BASE", "https://api.deepseek.com").rstrip("/")
    model = os.environ.get("SNAKE_API_MODEL", "deepseek-chat")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 1.25,
        "max_tokens": 900,
    }).encode("utf-8")
    req = urllib.request.Request(base + "/chat/completions", data=body, headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + key,
    })
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    return data["choices"][0]["message"]["content"]


def parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("模型没有返回 JSON")
    return json.loads(text[start:end + 1])


def build_prompt(content):
    palette = "、".join("%s(%s)" % (s["name"], s["body"]) for s in content["skins"])
    return (
        "你在为像素街机小游戏《霓虹贪吃蛇》写中文文案。"
        "视觉是纯黑背景、蓝色方块墙、黄色像素蛇、红色食物。\n"
        "请输出严格 JSON，不要 Markdown 代码块，结构如下：\n"
        '{"skins": ["6 个新的皮肤名，每个 4~6 个汉字，带一点电光/街机味"],'
        ' "achievements": [{"score": 30, "name": "4 字成就名", "text": "20~32 字的第二人称文案"}],'
        ' "tips": ["10 条一句式的游戏提示，每条不超过 28 字，语气轻松不爹味"]}\n'
        "成就分数固定为 30/80/150/250/400，按分数从低到高排列。\n"
        "现有皮肤配色：" + palette + "\n"
        "皮肤名要能对应这些颜色，不要出现颜色以外的意象堆砌。"
    )


def merge(content, fresh):
    names = [str(n).strip() for n in fresh.get("skins", [])]
    if len(names) != len(content["skins"]):
        raise ValueError("皮肤名数量不对：%d" % len(names))
    for skin, name in zip(content["skins"], names):
        if not 2 <= len(name) <= 8:
            raise ValueError("皮肤名长度异常：" + name)
        skin["name"] = name

    achievements = sorted(fresh.get("achievements", []), key=lambda a: a["score"])
    if [a["score"] for a in achievements] != [30, 80, 150, 250, 400]:
        raise ValueError("成就分数不对")
    for a in achievements:
        a["name"] = str(a["name"]).strip()[:8]
        a["text"] = str(a["text"]).strip()[:40]
    content["achievements"] = achievements

    tips = [str(t).strip() for t in fresh.get("tips", []) if str(t).strip()]
    if len(tips) < 6:
        raise ValueError("提示太少")
    content["tips"] = tips[:12]
    content["meta"]["generated_at"] = time.strftime("%Y-%m-%d")
    return content


def main():
    parser = argparse.ArgumentParser(description="用大模型刷新游戏文案")
    parser.add_argument("--dry-run", action="store_true", help="只打印，不覆盖文件")
    args = parser.parse_args()

    with open(CONTENT, encoding="utf-8") as f:
        content = json.load(f)

    print("请求模型中……")
    try:
        fresh = parse_json(call_model(build_prompt(content)))
        content = merge(content, fresh)
    except (urllib.error.URLError, ValueError, KeyError, json.JSONDecodeError) as exc:
        sys.exit("生成失败，原文件未改动：%s" % exc)

    text = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
    if args.dry_run:
        print(text)
        return

    shutil.copyfile(CONTENT, CONTENT + ".bak")
    with open(CONTENT, "w", encoding="utf-8") as f:
        f.write(text)
    print("已更新 %s（旧文件备份为 llm_content.json.bak）" % os.path.abspath(CONTENT))


if __name__ == "__main__":
    main()
