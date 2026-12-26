# -*- coding: utf-8 -*-
"""81 数理吉凶：只做“附属说明”，不参与打分（权重 0）。

本模块**不内置吉凶表**，也不输出吉/凶判定。原因写在 WHY_NOT 里，报告与 CLI 原样展示：
同一套五格数，市面至少三个流行版本的吉凶结论互不相同；而五格数本身取决于笔画口径
（康熙/简体两套本系统都提供），同一名字在两种口径下可以得出相反结论。
把它塞进权重，会让“笔画凑数”压过八字喜用这种有推演依据的信号。

对外只提供：
- numbers()：五格数（与 strokes.wuge 同源，保证口径一致）
- shuli_wuxing()：五格各自的尾数五行
- explain()：可展示的说明段落
"""
from __future__ import annotations
from .strokes import wuge, shuli

WHY_NOT = [
    ("版本冲突", "市面流行的 81 数表至少三个版本（熊崎氏五格、剖象法各派、台港改编本），同一个数的吉凶判定互不相同，无法确定以哪版为准。"),
    ("输入本身不稳", "81 数只吃笔画。本系统同时提供康熙笔画与现代简体笔画，同一名字两套口径的数不同，吉凶结论可能完全相反——这说明结论依赖口径而非名字本身。"),
    ("源流不同系", "五格剖象法成型于 20 世纪初日本（熊崎健翁），与子平八字、五行喜用不是同一体系的推演，二者拼接没有理论桥梁。"),
    ("不可证伪", "吉凶判定不与任何可观测结果绑定，无法统计检验，也无法用于候选排序——一旦进入权重，模型会朝“凑笔画吉数”优化，而不是朝真实用字质量优化。"),
    ("会挤掉有效信号", "81 数与八字喜用经常互相矛盾。若并入权重，等于用一套无依据的数去覆盖有依据的喜用判断。"),
]

DECISION = ("本系统对 81 数理吉凶的处置：**列入附属说明，权重 0，不参与排序**。"
            "报告中给出五格数与其尾数五行，供你自行对照外部数表；系统不给出吉凶结论，也不因吉数加分。")


def numbers(surname: str, given: str, mode: str = "kx") -> dict:
    return wuge(surname, given, mode)


def shuli_wuxing(nums: dict) -> dict:
    return {k: shuli(v) for k, v in nums.items()}


def explain(surname: str, given: str, mode: str = "kx") -> str:
    n = numbers(surname, given, mode)
    wx = shuli_wuxing(n)
    tag = "康熙笔画" if mode == "kx" else "现代简体笔画"
    lines = [f"五格（{tag}）：" + "／".join(f"{k} {v}（{wx[k]}）" for k, v in n.items()), ""]
    lines.append(DECISION)
    lines.append("")
    lines.append("为什么不采用：")
    for i, (t, why) in enumerate(WHY_NOT, 1):
        lines.append(f"{i}. **{t}**：{why}")
    return "\n".join(lines)
