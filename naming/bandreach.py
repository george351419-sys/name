"""P142：笔画带的「可达性」——池子本身长什么样。

用户在界面上看到「只看带内」时名单全是同一个笔画和，第一反应是「是不是算错了」。
其实不是：T1T2 池里 x＝17 有两万多组，x＝5 只有 8 组，x＝2 一组都没有。
这里是纯组合学的数（谁跟谁配），不含五行、谐音、性别任何门槛——
所以它只能解释「池子有多宽」，不能解释「过门槛还剩多少」。

口径（两端同一份，前端见 web/app.js 的 spanOf）：
  · 池 = 字库里 tier 为 T1/T2 的全部字（约 1,018 字），不分性别、不分宜名层；
  · 一组 = 两个不同的字（字序不重复计），所以总组数 = n·(n-1)/2；
  · x = 两字笔画和，笔画按 stroke_mode（kx 康熙 / cn 简体）取。
"""
from __future__ import annotations

from collections import Counter
from typing import Dict

from .strokes import strokes as _strokes

TIERS = ("T1", "T2")


def pool_span(chars, mode: str = "kx", tiers=TIERS) -> Dict[str, object]:
    """chars：字符对象列表（有 .ch/.tier）。返回 {n, total, byX:{x: 组数}}。"""
    xs = [_strokes(c.ch, mode) for c in chars if getattr(c, "tier", "") in tiers]
    xs = [v for v in xs if v]          # 缺笔画数据的字不参与（否则会把 0 也算成一个和）
    cnt: Counter = Counter()
    n = len(xs)
    for i in range(n):
        a = xs[i]
        for j in range(i + 1, n):
            cnt[a + xs[j]] += 1
    return {"n": n, "total": n * (n - 1) // 2, "byX": dict(sorted(cnt.items()))}


def band_points(span: Dict[str, object], band, floor: int = 50) -> Dict[str, object]:
    """把带里的每个 x 摘出来，缺的补 0——界面要能明说「这个带子里一组都没有」。"""
    by = span.get("byX") or {}
    total = span.get("total") or 0
    out = []
    for x in sorted(set(band or []), key=lambda v: (-(by.get(v, 0)), v)):
        k = int(by.get(x, 0))
        out.append({"x": x, "n": k,
                    "pct": round(100.0 * k / total, 2) if total else 0.0,
                    "thin": k < max(1, floor)})      # floor 默认 50：低于这个数基本出不了名字
    return {"n": span.get("n"), "total": total, "points": out}
