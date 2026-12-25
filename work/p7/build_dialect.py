# -*- coding: utf-8 -*-
"""方言路数据：粤语（Jyutping）取自 Unihan 15.0.0 kCantonese，覆盖率实测 100%（3590/3590）。

闽南语、吴语（含台州话）无权威开放字音表可下载，本版不接，属明确数据缺口：
- 闽南语：教育部《臺灣閩南語常用詞辭典》有词无单字全表，g0v moedict 镜像已失效（404）；
- 吴语：无统一字音标准，各点（上海/苏州/台州）分歧大，须逐点采音，不能一表通用。
"""
import csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROWS = list(csv.DictReader(open(os.path.join(ROOT, "字义路成品表_V1.3_3590字.csv"), encoding="utf-8-sig")))
POOL = set(__import__("naming.nameable", fromlist=["x"]).WHITELIST)

INITIALS = ["gw", "kw", "ng", "b", "p", "m", "f", "d", "t", "n", "l",
            "g", "k", "h", "w", "z", "c", "s", "j"]


def parse(syl: str):
    """Jyutping 音节 → (声母, 韵母, 声调)。无声母记空串。"""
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
    cant = {}
    for line in open("/tmp/u15/Unihan_Readings.txt", encoding="utf-8"):
        if "\tkCantonese\t" in line:
            p = line.rstrip("\n").split("\t")
            cant[chr(int(p[0][2:], 16))] = p[2].split()[0]
    out = []
    miss = []
    for r in ROWS:
        ch = r["字"]
        j = cant.get(ch, "")
        ini, fin, tone = parse(j)
        if not j:
            miss.append(ch)
        out.append([ch, j, ini, fin, tone, "unihan" if j else "缺",
                    "1" if ch in POOL else "0"])
    p = os.path.join(ROOT, "naming/data/dialect.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["字", "粤拼", "粤声母", "粤韵母", "粤声调", "方言来源", "在名池"])
        w.writerows(out)
    cov = len(ROWS) - len(miss)
    print("粤拼覆盖 %d/%d (%.1f%%)｜缺 %s" % (cov, len(ROWS), 100.0 * cov / len(ROWS), "".join(miss[:30])))
    print("名池覆盖", sum(1 for x in out if x[6] == "1" and x[1]), "/", sum(1 for x in out if x[6] == "1"))


if __name__ == "__main__":
    main()
