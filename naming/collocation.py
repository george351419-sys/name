# -*- coding: utf-8 -*-
"""P25 搭配自然度：两个字的**语义关系**读起来像不像一个名字。

只看三件事，全部可解释：
  1. 语义重复（两字同义类，如 沁泽=滋润+滋润、清澄+澄澈）
  2. 同类堆叠（两字同属 器物／动作／地名／德性，如 墨砚、湘洛、德信）
  3. 意象＋德性／意象＋形貌 的自然搭配给小加成

不判断好恶：不罚「偏文」「偏冷」，那属于雅度与稀缺度的事。
"""
from __future__ import annotations
from typing import List

# 义类 → 大类
CAT = {}
for _k in ("海天 波涛 清澄 滋润 流泉 水边地景 深广 云霞 雨雪 雷电气象 天色清明 光明 晴暗 "
           "时节 温暖 花草 香草芳美 茂盛 蔬谷 树木 果木 草木生长 柔韧 山形 高峻 山谷水流 "
           "石质 玉色光 玉声 美玉 培厚 平坦 光热火性 寒冽 禾谷 云霞 ").split():
    CAT[_k] = "意象"
for _k in ("德性 诚信 福禄 安宁 思虑 安舒 情志 女德婉顺 女名 德行才俊").split():
    CAT[_k] = "德性"
for _k in ("玉饰佩 金属器物 楼阁建筑 竹木器 简册 器物 丝帛 色彩 玉部·其它 文墨 衣饰").split():
    CAT[_k] = "器物"
for _k in ("洗涤 纺织动作 治水 行走 言语 培厚 繁复 舟行 饮食 滋养").split():
    CAT[_k] = "动作" if _k != "雨雪" else "意象"
for _k in ("江河专名 城邑 水边地景 地势 居所 土地城邑 祭祀").split():
    CAT[_k] = "地名"
for _k in ("容貌美 眼目 头面 仪态").split():
    CAT[_k] = "形体"

# 同类堆叠的扣分
STACK = {"器物": 0.35, "动作": 0.30, "地名": 0.30, "德性": 0.25, "形体": 0.20}
SAME_CLASS = 0.55       # 两字同义类：语义重复
BONUS = 0.15            # 意象 + 德性／形体

LABEL = {"器物": "器物叠用", "动作": "动作叠用", "地名": "地名叠用",
         "德性": "德性叠用", "形体": "形貌叠用"}


def score(chars: List) -> dict:
    """返回 {score:[0,1], penalty, hits:[...]}；单字名直接满分。"""
    ys = [(getattr(c, "y", "") or "") for c in chars]
    cs = [(CAT.get(y, "其它") if y else "") for y in ys]
    if len(chars) < 2 or not all(ys):
        return {"score": 1.0, "penalty": 0.0, "hits": []}
    pen, hits = 0.0, []
    a, b = ys[0], ys[1]
    if a == b:
        pen += SAME_CLASS
        hits.append(f"两字同义类（{a}）语义重复 −{SAME_CLASS:.2f}")
    ca, cb = cs[0], cs[1]
    if ca == cb and ca in STACK and a != b:
        pen += STACK[ca]
        hits.append(f"{LABEL[ca]}（{a}＋{b}）−{STACK[ca]:.2f}")
    pair = {ca, cb}
    if pair == {"意象", "德性"} or pair == {"意象", "形体"}:
        pen -= BONUS
        hits.append(f"意象＋{'德性' if '德性' in pair else '形貌'}搭配 +{BONUS:.2f}")
    pen = max(-BONUS, min(1.0, pen))
    # P140：奖分（pen 可为 −0.15）以前直接算成 1.15，越过了自己声明的 [0,1] 上界，
    # 于是同一个名字在引擎里比网页高 0.0114（0.076×0.15）。前端一直夹在 1.00，这里补齐上界。
    return {"score": round(min(1.0, max(0.0, 1.0 - pen)), 3), "penalty": round(pen, 3), "hits": hits}
