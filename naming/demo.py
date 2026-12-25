# -*- coding: utf-8 -*-
"""python3 -m naming.demo  → 生成 naming/demo/*.json 与 候选样例.md"""
from __future__ import annotations
import json, os
from .service import run, get_lib
from .generator import generate_grouped

CASES = [
    dict(tag="A_女_20261221_深圳", surname="李", birth="2026-12-21 10:00", sex="female", lon=114.06),
    dict(tag="B_男_20260520_上海", surname="陈", birth="2026-05-20 08:30", sex="male", lon=121.47),
    dict(tag="C_四柱直给", surname="王", chart="甲辰 丙寅 壬午 丁未", sex="male"),
]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo")
os.makedirs(OUT, exist_ok=True)
lines = ["# 起名引擎候选样例（v0.6 · 字库 V1.4 3590 字 · 名池 1,200 · 康熙口径 · 含粤语读音）", "",
         "> 说明：已接入「连读谐音硬门槛」「风格偏好」「必含/避讳字」，候选为五行合规＋音韵＋风格的机选池；重名率与方言读音仍需人工终筛。", "",
         "> 评分口径 v0.6：五行 0.45／覆盖 0.15／音韵 0.13／字质 0.08／字形 0.07／方言 0.03／风格 0.05／稀缺 0.04／中立 −0.10；硬门槛＝元素契合≥0.5 且不撞谐音负面词。",
         "> 方言：粤语 Jyutping（Unihan 15.0.0，全表 100% 覆盖），撞忌语与同音堆叠只提示并小幅扣分；闽南语、吴语未接。",
         "> 81 数理吉凶：只在单名报告里作附属说明，权重 0——理由见 README「为什么不采用 81 数理吉凶」。",
         "> 字形路可切两种笔画口径：康熙（默认，按康熙字典部首＋残笔）／现代简体（写字、签名直观）。两口径下约 1,771 字笔画不同，排名会变。", ""]
for c in CASES:
    p, cands = run(c["surname"], birth=c.get("birth"), sex=c["sex"],
                   lon=c.get("lon"), chart=c.get("chart"), top=15)
    groups = generate_grouped(p, get_lib(), surname=c["surname"], per_group=4)
    data = {"case": c["tag"], "profile": p.to_dict(), "notes": p.notes,
            "summary": p.summary_line(),
            "candidates": [{"name": x.name, "score": x.score, **x.detail} for x in cands],
            "groups": {k: [{"name": x.name, "score": x.score, "why": x.detail["why"]} for x in v]
                       for k, v in groups.items()}}
    with open(os.path.join(OUT, c["tag"] + ".json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    lines += [f"## {c['tag']}（姓 {c['surname']}）", "", f"**八字**：{p.summary_line()}", ""]
    lines += ["| # | 姓名 | 得分 | 五行 | 粤拼 | 依据 |", "|---|---|---|---|---|---|"]
    for i, x in enumerate(cands[:10], 1):
        wx = "".join(y["wx"] for y in x.detail["chars"])
        jp = " ".join(r["syl"] for r in x.detail.get("dialect", {}).get("readings", []))
        lines.append(f"| {i} | {x.name} | {x.score:.3f} | {wx} | {jp} | {x.detail['why']} |")
    lines.append("")
    lines.append("分组备选：" + "；".join(f"{k}→" + "、".join(z.name for z in v) for k, v in groups.items()))
    lines.append("")
with open(os.path.join(OUT, "候选样例.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

# 简体口径对照：同一八字同一策略，换现代简体笔画
p_a = None
from .bazi_adapter import analyze as _an
p_a = _an(birth="2026-12-21 10:00", sex="female", lon=114.06)
_, kx_c = run("李", birth="2026-12-21 10:00", sex="female", lon=114.06, top=12,
              style="温润", stroke_mode="kx")
_, cn_c = run("李", birth="2026-12-21 10:00", sex="female", lon=114.06, top=12,
              style="温润", stroke_mode="cn")
cl = ["# 字形路口径对照（同一八字：2026-12-21 10:00 女 · 姓李 · 风格温润）", "",
      f"**八字**：{p_a.summary_line()}", "",
      "| # | 康熙口径候选 | 得分 | 简体口径候选 | 得分 |", "|---|---|---|---|---|"]
for i in range(12):
    a = kx_c[i] if i < len(kx_c) else None
    b = cn_c[i] if i < len(cn_c) else None
    cl.append(f"| {i+1} | {a.name if a else '—'} | {a.score:.3f} | {b.name if b else '—'} | {b.score:.3f} |" if a and b
              else f"| {i+1} | {'—' if not a else a.name} | {'—' if not a else round(a.score,3)} | {'—' if not b else b.name} | {'—' if not b else round(b.score,3)} |")
cl += ["", "## 单名两口径五格对照", "",
       "| 名 | 康熙笔画(字) | 简体笔画(字) | 康熙五格 | 康熙三才 | 简体五格 | 简体三才 | 康熙得分 | 简体得分 |",
       "|---|---|---|---|---|---|---|---|---|"]
from .strokes import compare as _cmp, strokes as _st
from .scoring import score as _score
lib0 = get_lib()
for nm in ("柔玉", "柔瑾", "祉柔", "纪瑶", "柔祉"):
    if not all(lib0.get(c) for c in nm):
        continue
    cmp = _cmp("李", nm)
    kxs = "/".join(str(_st(c, "kx")) for c in nm)
    cns = "/".join(str(_st(c, "cn")) for c in nm)
    sk = _score(nm, [lib0.get(c) for c in nm], p_a, "李", 0.0, lib0, style="温润", stroke_mode="kx")
    scn = _score(nm, [lib0.get(c) for c in nm], p_a, "李", 0.0, lib0, style="温润", stroke_mode="cn")
    f1 = "/".join(str(cmp["kx"]["wuge"][k]) for k in ("天格", "人格", "地格", "外格", "总格"))
    f2 = "/".join(str(cmp["cn"]["wuge"][k]) for k in ("天格", "人格", "地格", "外格", "总格"))
    cl.append(f"| {nm} | {kxs} | {cns} | {f1} | {cmp['kx']['sancai']} | {f2} | {cmp['cn']['sancai']} | "
              f"{sk.score:.3f} | {scn.score:.3f} |")
cl += ["", "> 五格顺序：天格/人格/地格/外格/总格。数理五行取尾数（1/2 木、3/4 火、5/6 土、7/8 金、9/0 水）。",
       "> 结论：两口径不是同一套数，属并列可选，不互为替代；家长按习惯选一套后全流程一致即可。"]
with open(os.path.join(OUT, "口径对照.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(cl))

# 风格对比样例：同一八字，三种风格
from .report import render_batch
base = dict(surname="李", birth="2026-12-21 10:00", sex="female", lon=114.06)
for st in ("雅致", "大气", "温润"):
    p, cands = run(base["surname"], birth=base["birth"], sex=base["sex"],
                   lon=base["lon"], top=6, style=st)
    md = render_batch("李", cands, p, get_lib(), st, extra_note=f"风格对比：{st}")
    with open(os.path.join(OUT, f"报告_风格{st}.md"), "w", encoding="utf-8") as f:
        f.write(md)

# 单名深评样例
p, _ = run("李", birth=base["birth"], sex=base["sex"], lon=base["lon"], top=3)
from .scoring import score
lib = get_lib()
sc = score("柔玉", [lib.get("柔"), lib.get("玉")], p, "李", 0.0, lib, style="温润")
with open(os.path.join(OUT, "报告_李柔玉.md"), "w", encoding="utf-8") as f:
    f.write(render_batch("李柔玉", [sc], p, lib, "温润", extra_note="指定单名深评"))

# 方言（粤语）风险示例
from .dialect import scan as _dscan
from .service import get_lib as _gl
_lib = _gl()
rows = []
for nm in ("舒", "诗思", "思诗", "柔玉", "瑾瑶", "苦", "伞", "书", "输", "四"):
    chs = [_lib.get(c) for c in nm]
    if not all(chs):
        continue
    r = _dscan(chs)
    rows.append(f"| {nm} | {' '.join(x['syl'] for x in r['readings'])} | {r['score']:.2f} | {r['note']} |")
md = ["# 方言路（粤语）风险示例", "",
      "> 粤拼取 Unihan 15.0.0 kCantonese（广州话），全表 3,590 字 100% 覆盖。",
      "> 忌讳词表为**有限表**（11 条），只作提示与小幅扣分，不整名剔除；方言维度权重 0.03。", "",
      "| 名 | 粤拼 | 方言得分 | 判定 |", "|---|---|---|---|"] + rows + [
      "", "## 为什么不拦死", "",
      "方言忌讳是**地域性的**：舒=syu1 与「输」同音在粤语区确要避，但普通话区无此忌。"
      "本系统面向全国取名，方言只做提示，让家长按家庭语言环境自行定夺，不代替家长做地域性判断。", "",
      "## 数据缺口", "",
      "- 闽南语：教育部《臺灣閩南語常用詞辭典》有词无单字全表，g0v moedict 镜像已失效（404），未接；",
      "- 吴语（上海/苏州/台州）：无统一字音标准，各点分歧大，须逐点采音，不能一表通用，未接。"]
with open(os.path.join(OUT, "方言风险示例.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md))

# 谐音拦截演示
from .scoring import score as _sc
de = lib.get("德")
blocked = _sc("德", [de], p, "吴", 0.0, lib) is None
kept = _sc("德", [de], p, "李", 0.0, lib) is not None
with open(os.path.join(OUT, "谐音拦截示例.md"), "w", encoding="utf-8") as f:
    f.write("# 谐音硬门槛示例\n\n"
            f"- 吴德 → {'已拦截' if blocked else '未拦截（异常）'}：整名拼音 wude，命中「无德」\n"
            f"- 李德 → {'保留' if kept else '误杀（异常）'}：lide 不成负面词\n"
            "- 口径：只拦多音节成词谐音，单音节不拦，避免误伤 思(si)、诗(shi)\n")
print("written", OUT)
