# -*- coding: utf-8 -*-
"""p7：双口径笔画（康熙/简体）＋ 字频（重名度）＋ 音韵路 V2.2 并表 → 成品表 V1.3 与引擎数据。

数据源：
- 笔画：Unihan 15.0.0（kTotalStrokes 现代笔画；kRSKangXi 部首+残笔 → 康熙笔画）
- 字频：rime-essay 语料字频表（essay.txt，按频次降序）
- 音韵：飞书《字五行_8105字音韵路初稿_V2.2》01 全量8105（本会话已导出 work/p7_yy8105.csv）
"""
import csv, json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAD = ("一1 丨1 丶1 丿1 乙1 亅1 二2 亠2 人2 儿2 入2 八2 冂2 冖2 冫2 几2 凵2 刀2 力2 勹2 匕2 匚2 匸2 十2 卜2 卩2 厂2 厶2 又2 "
 "口3 囗3 土3 士3 夂3 夊3 夕3 大3 女3 子3 宀3 寸3 小3 尢3 尸3 屮3 山3 巛3 工3 己3 巾3 干3 幺3 广3 廴3 廾3 弋3 弓3 彐3 彡3 彳3 "
 "心4 戈4 戶4 手4 支4 攴4 文4 斗4 斤4 方4 无4 日4 曰4 月4 木4 欠4 止4 歹4 殳4 毋4 比4 毛4 氏4 气4 水4 火4 爪4 父4 爻4 爿4 片4 牙4 牛4 犬4 "
 "玄5 玉5 瓜5 瓦5 甘5 生5 用5 田5 疋5 疒5 癶5 白5 皮5 皿5 目5 矛5 矢5 石5 示5 禸5 禾5 穴5 立5 "
 "竹6 米6 糸6 缶6 网6 羊6 羽6 老6 而6 耒6 耳6 聿6 肉6 臣6 自6 至6 臼6 舌6 舛6 舟6 艮6 色6 艸6 虍6 虫6 血6 行6 衣6 襾6 "
 "見7 角7 言7 谷7 豆7 豕7 豸7 貝7 赤7 走7 足7 身7 車7 辛7 辰7 辵7 邑7 酉7 釆7 里7 "
 "金8 長8 門8 阜8 隶8 隹8 雨8 青8 非8 面9 革9 韋9 韭9 音9 頁9 風9 飛9 食9 首9 香9 "
 "馬10 骨10 高10 髟10 鬥10 鬯10 鬲10 鬼10 魚11 鳥11 鹵11 鹿11 麥11 麻11 黃12 黍12 黑12 黹12 "
 "黽13 鼎13 鼓13 鼠13 鼻14 齊14 齒15 龍16 龜16 龠17").split()
RS = [int(x[1:]) for x in RAD]
assert len(RAD) == 214

SHU_LI = {1: "木", 2: "木", 3: "火", 4: "火", 5: "土", 6: "土", 7: "金", 8: "金", 9: "水", 0: "水"}


def shuli(n: int) -> str:
    """数理五行（尾数法）：1/2 木、3/4 火、5/6 土、7/8 金、9/0 水。"""
    return SHU_LI[n % 10]


def _parse(path, field):
    out = {}
    for line in open(path, encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        p = line.rstrip("\n").split("\t")
        if len(p) >= 3 and p[1] == field:
            out[int(p[0][2:], 16)] = p[2]
    return out


def load_unihan(d="/tmp/u15"):
    tot = _parse(d + "/Unihan_IRGSources.txt", "kTotalStrokes")
    rsk = _parse(d + "/Unihan_RadicalStrokeCounts.txt", "kRSKangXi")
    var = {}
    for line in open(d + "/Unihan_Variants.txt", encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        p = line.rstrip("\n").split("\t")
        if len(p) >= 3 and p[1] == "kTraditionalVariant":
            var[int(p[0][2:], 16)] = [int(x.split("<")[0][2:], 16) for x in p[2].split()]
    return tot, rsk, var


def build():
    tot, rsk, var = load_unihan()

    def rs(cp):
        v = rsk.get(cp)
        if v:
            r, res = v.split(".")[:2]
            r = int(r)
            if 1 <= r <= 214:
                return RS[r - 1] + int(res)
        return None

    def kx(cp):
        """康熙口径。
        判别：kTraditionalVariant 里含本字 ⇒ 本字本身就是康熙字头（了/干/里/后/台/只/家/才），取本字；
        不含本字 ⇒ 只是简体，用繁体字身的部首笔画（娅→婭、说→說、为→為），多个繁体取最大（发→發/髮）。
        早版一律取最大，把 了 判成 瞭(17)、才 判成 纔(23)、千 判成 韆(24)，属误判，已废弃。"""
        own = rs(cp)
        vs = [t for t in var.get(cp, []) if t != cp]
        cand = [rs(t) for t in vs if rs(t)]
        if own is not None and cp in var.get(cp, []):
            return own, "本字"
        if cand:
            return max(cand), "繁体"
        return (own, "本字") if own is not None else (None, "缺")

    def cn(cp):
        v = tot.get(cp)
        return int(v.split()[0]) if v else None

    rows = list(csv.DictReader(open(os.path.join(ROOT, "字义路成品表_V1.2_3590字.csv"), encoding="utf-8-sig")))

    # 字频
    freq = {}
    for line in open("/tmp/essay.txt", encoding="utf-8"):
        k, _, v = line.rstrip("\n").partition("\t")
        if len(k) == 1 and k not in freq:
            try:
                freq[k] = int(v)
            except ValueError:
                pass
    ranks = [k for k, _ in sorted(freq.items(), key=lambda x: -x[1])]
    rank = {ch: i + 1 for i, ch in enumerate(ranks)}
    import math
    mx = math.log(max(freq.values()) + 1)

    # 音韵
    yy = {}
    rows_yy = list(csv.reader(open(os.path.join(ROOT, "work/p7_yy8105.csv"), encoding="utf-8")))
    for r in rows_yy[2:]:                      # 第 1 行标题、第 2 行表头
        if len(r) < 11:
            continue
        ch = (r[1] or "").strip()
        if len(ch) == 1:
            yy[ch] = {"拼音": r[2], "现代声母": r[3], "中古声母": r[4], "五音": r[7],
                      "五行": r[8], "证据等级": r[9]}

    out = []
    for r in rows:
        ch = r["字"]
        cp = ord(ch)
        k, src = kx(cp)
        c = cn(cp)
        f = freq.get(ch, 0)
        scarce = 1 - (math.log(f + 1) / mx) if f else 1.0
        y = yy.get(ch, {})
        out.append({
            "pos": int(r["位次"]), "ch": ch, "py": r["拼音"],
            "wx": r["五行值"], "gr": r["置信档"], "basis": r["依据"],
            "flag": r["口径标记"], "src": r["来源批次"], "status": r["status"],
            "kx": k, "kx_src": src, "cn": c,
            "sl_kx": shuli(k) if k else "", "sl_cn": shuli(c) if c else "",
            "freq": f, "rank": rank.get(ch, ""), "scarce": round(scarce, 3),
            "yy_wx": (y.get("五行") or "").strip(), "wuyin": (y.get("五音") or "").strip(),
            "mj_sm": (y.get("中古声母") or "").strip(), "yy_gr": (y.get("证据等级") or "").strip(),
        })
    json.dump(out, open(os.path.join(ROOT, "work/p7/p7.json"), "w"), ensure_ascii=False)

    # 引擎数据文件
    os.makedirs(os.path.join(ROOT, "naming/data"), exist_ok=True)
    with open(os.path.join(ROOT, "naming/data/strokes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["字", "康熙笔画", "简体笔画", "笔画来源"])
        for x in out:
            w.writerow([x["ch"], x["kx"] or "", x["cn"] or "", x["kx_src"]])
    with open(os.path.join(ROOT, "naming/data/freq.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["字", "字频", "频次名次", "稀缺度"])
        for x in out:
            w.writerow([x["ch"], x["freq"], x["rank"], x["scarce"]])
    with open(os.path.join(ROOT, "naming/data/yinyun.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["字", "音韵五行", "五音", "中古声母", "音韵证据等级"])
        for x in out:
            if x["yy_wx"]:
                w.writerow([x["ch"], x["yy_wx"], x["wuyin"], x["mj_sm"], x["yy_gr"]])

    # 成品表 V1.3
    cols = ["位次", "字", "拼音", "五行值", "置信档", "依据", "备值", "口径标记", "来源批次", "status",
            "康熙笔画", "简体笔画", "数理五行康熙", "数理五行简体", "音韵五行", "五音", "中古声母",
            "音韵证据等级", "字频", "频次名次", "稀缺度"]
    with open(os.path.join(ROOT, "字义路成品表_V1.3_3590字.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(cols)
        for x in out:
            w.writerow([x["pos"], x["ch"], x["py"], x["wx"], x["gr"], x["basis"], "", x["flag"], x["src"], x["status"],
                        x["kx"] or "", x["cn"] or "", x["sl_kx"], x["sl_cn"], x["yy_wx"], x["wuyin"], x["mj_sm"],
                        x["yy_gr"], x["freq"], x["rank"], x["scarce"]])

    # 读数
    kx_only = sum(1 for x in out if x["kx"] and x["cn"] and x["kx"] != x["cn"])
    yy_hit = sum(1 for x in out if x["yy_wx"])
    same = sum(1 for x in out if x["yy_wx"] and x["yy_wx"] == x["wx"])
    sl_diff = sum(1 for x in out if x["sl_kx"] and x["sl_cn"] and x["sl_kx"] != x["sl_cn"])
    print("双口径笔画不同:", kx_only, "/", len(out))
    print("数理五行两口径不同:", sl_diff)
    print("音韵路覆盖:", yy_hit, "与字义五行同值:", same,
          "覆盖率 %.1f%%" % (100.0 * yy_hit / len(out)))
    print("音韵证据等级:", dict(collections.Counter(x["yy_gr"] for x in out if x["yy_wx"])))
    print("字频缺:", sum(1 for x in out if not x["freq"]))
    print("康熙缺:", [x["ch"] for x in out if not x["kx"]])


if __name__ == "__main__":
    build()
