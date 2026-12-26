# -*- coding: utf-8 -*-
"""P42：把批7 补标的 13 字并进成品表，出 V1.5（3,603 字），并补齐这 13 字的笔画与粤拼。

修的两个旧账（P41 体检发现）：
1. 批7 13 字（岚岫潇岑崧磊屿岐峤桐崟嶙暐）只并进了网页导出脚本，没并进 naming/ 读的成品表
   → 引擎池 1,210 字、网页池 1,223 字，同一输入两边结果不同。
2. 这 13 字在成品表里康熙/简体笔画都是 0 → 网页五格与数理按 0 笔算，说明文字失真。
   笔画权威值其实一直在 naming/data/strokes.csv 里（岚 12/7、潇 20/14…），只是没人合并。

用法：PYTHONPATH=. python3 work/p42/build_v15.py
"""
import csv, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from naming.nameable import WHITELIST  # noqa: E402

V14 = os.path.join(ROOT, "字义路成品表_V1.4_3590字.csv")
V15 = os.path.join(ROOT, "字义路成品表_V1.5_3603字.csv")
B7 = os.path.join(ROOT, "naming/data/字义路补标_批7_13字.csv")
STROKES = os.path.join(ROOT, "naming/data/strokes.csv")
FREQ = os.path.join(ROOT, "naming/data/freq.csv")
DIALECT = os.path.join(ROOT, "naming/data/dialect.csv")
UNIHAN = "/tmp/u15/Unihan_Readings.txt"

INITIALS = ["gw", "kw", "ng", "b", "p", "m", "f", "d", "t", "n", "l",
            "g", "k", "h", "w", "z", "c", "s", "j"]
TAIL = {1: "木", 2: "木", 3: "火", 4: "火", 5: "土", 6: "土", 7: "金", 8: "金", 9: "水", 0: "水"}


def parse_jyut(syl):
    """Jyutping 音节 → (声母, 韵母, 声调)。与 work/p7/build_dialect.py 同一套规则。"""
    s = (syl or "").strip().lower()
    tone = ""
    if s and s[-1].isdigit():
        tone, s = s[-1], s[:-1]
    ini = ""
    for x in INITIALS:
        if s.startswith(x) and len(s) > len(x):
            ini, s = x, s[len(x):]
            break
    return ini, s, tone


def main():
    base = list(csv.DictReader(open(V14, encoding="utf-8-sig")))
    header = list(base[0].keys())
    have = {r["字"] for r in base}

    st = {r["字"]: r for r in csv.DictReader(open(STROKES, encoding="utf-8-sig"))}
    fq = {r["字"]: r for r in csv.DictReader(open(FREQ, encoding="utf-8-sig"))}
    cant = {}
    if os.path.exists(UNIHAN):
        for line in open(UNIHAN, encoding="utf-8"):
            if "\tkCantonese\t" in line:
                p = line.rstrip("\n").split("\t")
                cant[chr(int(p[0][2:], 16))] = p[2].split()[0]

    new_rows, fixed = [], 0
    for r in csv.DictReader(open(B7, encoding="utf-8-sig")):
        ch = r["字"]
        if ch in have:
            continue
        kx = int(st.get(ch, {}).get("康熙笔画") or 0)
        cn = int(st.get(ch, {}).get("简体笔画") or 0)
        if kx <= 0 or cn <= 0:
            raise SystemExit(f"笔画仍缺失：{ch} kx={kx} cn={cn}")
        j = cant.get(ch, "")
        ini, fin, tone = parse_jyut(j)
        row = {k: "" for k in header}
        row.update({
            "位次": "9999", "字": ch, "拼音": r["拼音"], "五行值": r["五行值"],
            "置信档": r["置信档"], "依据": r["依据"], "备值": "",
            "口径标记": r.get("口径标记", "批7补标"), "来源批次": r.get("来源批次", ""),
            "status": "approved",
            "康熙笔画": str(kx), "简体笔画": str(cn),
            "数理五行康熙": TAIL[kx % 10], "数理五行简体": TAIL[cn % 10],
            "音韵五行": "", "五音": "", "中古声母": "", "音韵证据等级": "",
            "字频": fq.get(ch, {}).get("字频", ""),
            "频次名次": fq.get(ch, {}).get("频次名次", ""),
            "稀缺度": fq.get(ch, {}).get("稀缺度", ""),
            "粤拼": j, "粤声母": ini, "粤韵母": fin, "粤声调": tone,
            "方言来源": "unihan" if j else "缺",
            "在名池": "1" if ch in WHITELIST else "0",
        })
        new_rows.append(row)
        fixed += 1

    with open(V15, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(base)
        w.writerows(new_rows)
    print(f"V1.5 写出：{len(base)} + {fixed} = {len(base) + fixed} 字")

    # 方言表补这 13 行（原 3,590 行原样保留，只追加）
    have_d = {r["字"] for r in csv.DictReader(open(DIALECT, encoding="utf-8-sig"))}
    add = []
    for m in new_rows:
        if m["字"] in have_d:
            continue
        add.append([m["字"], m["粤拼"], m["粤声母"], m["粤韵母"], m["粤声调"],
                    m["方言来源"], m["在名池"]])
    if add:
        with open(DIALECT, "a", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(add)
    print(f"dialect.csv 追加 {len(add)} 行，现 {len(have_d) + len(add)} 字")

    # 自检：引擎池必须等于名池，且 13 字齐全、笔画非 0
    from naming.service import get_lib
    lib = get_lib()
    miss = [c for c in "岚岫潇岑崧磊屿岐峤桐崟嶙暐" if c not in lib.by_ch]
    from naming.strokes import strokes
    zero = [c for c in "岚岫潇岑崧磊屿岐峤桐崟嶙暐" if strokes(c, "kx") <= 0 or strokes(c, "cn") <= 0]
    print(f"引擎池 {len(lib.chars)} 字／缺失 {len(miss)} 字／笔画为 0 的 {len(zero)} 字")
    assert len(lib.chars) == 3603 and not miss and not zero


if __name__ == "__main__":
    main()
