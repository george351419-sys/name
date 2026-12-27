# -*- coding: utf-8 -*-
"""P163：雅名库——把「别人已经起好、公认好听」的成品名收成一张表。

为什么要这张表：现在的生成是「从 1,223 个字的池子里两两组对再打分」，
它保证了五行/笔画/顺口这些硬条件，但从没保证「这个名字读起来像个好名字」。
雅度那一项只给单字打分（1—5 级），两个高分字凑在一起未必好听——「同义类堆叠」
那种就是典型。雅名库是补这一层：名字是人挑过的，只要它的字都在名池里、
笔画与五行算得出来，就直接进候选，与枚举出来的名字同一个尺子排序。

数据从哪来：只收《诗经》《楚辞》里被公开整理页逐条标了篇名的名字
（起名研究会、搜狐「100 个出自诗经楚辞的好名字」等，URL 见下）。
**没有收短视频里的名字**——那些基本是这两处的再包装，且抓不到可核对的原始清单，
收了也无法给出来源。宁可少，不要来源不明的。
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(ROOT, "naming", "data")
WEB = os.path.join(ROOT, "web")

SRC_SOHU = "https://www.sohu.com/a/1070519413_122656004"
SRC_SHT = "http://www.shturl.cc/2cf03aa482587e265a26833a974ead7c"
SRC_RRD = "https://m.renrendoc.com:8443/paper/437405734.html"

# 名, 类, 篇名（能核的写上，核不到的留 —）, 来源
ROWS = [
    ("蓁蓁", "诗经", "周南·桃夭", SRC_SOHU),
    ("静姝", "诗经", "邶风·静女", SRC_SOHU),
    ("炜彤", "诗经", "邶风·静女", SRC_SOHU),
    ("洵美", "诗经", "邶风·静女", SRC_SOHU),
    ("燕婉", "诗经", "邶风·新台", SRC_SOHU),
    ("灵雨", "诗经", "鄘风·定之方中", SRC_SOHU),
    ("芃芃", "诗经", "鄘风·载驰", SRC_SOHU),
    ("琇莹", "诗经", "卫风·淇奥", SRC_SOHU),
    ("巧倩", "诗经", "卫风·硕人", SRC_SOHU),
    ("琼琚", "诗经", "卫风·木瓜", SRC_SOHU),
    ("徽因", "诗经", "大雅·思齐", SRC_SOHU),
    ("琼瑶", "诗经", "卫风·木瓜", SRC_SOHU),
    ("惠然", "诗经", "邶风·终风", SRC_SOHU),
    ("淑慎", "诗经", "邶风·燕燕", SRC_SOHU),
    ("燕飞", "诗经", "邶风·燕燕", SRC_SOHU),
    ("如云", "诗经", "鄘风·君子偕老", SRC_SOHU),
    ("静好", "诗经", "郑风·女曰鸡鸣", SRC_SOHU),
    ("琬琰", "楚辞", "远游", SRC_SOHU),
    ("舒窈", "诗经", "陈风·月出", SRC_SOHU),
    ("斯容", "诗经", "周颂·振鹭", SRC_SOHU),
    ("蕙若", "楚辞", "离骚", SRC_SOHU),
    ("沅湘", "楚辞", "九歌·湘君", SRC_SOHU),
    ("安歌", "楚辞", "九歌·东皇太一", SRC_SOHU),
    ("清馨", "楚辞", "九歌·山鬼", SRC_SOHU),
    ("婵媛", "楚辞", "九章", SRC_SOHU),
    ("未央", "楚辞", "九歌·云中君", SRC_SOHU),
    ("嘉卉", "诗经", "小雅·四月", SRC_SOHU),
    ("文茵", "诗经", "秦风·小戎", SRC_SOHU),
    ("素衣", "诗经", "唐风·扬之水", SRC_SOHU),
    ("云霏", "楚辞", "九章·涉江", SRC_SOHU),
    ("佳若", "楚辞", "九叹", SRC_SOHU),
    ("愉乐", "楚辞", "九章", SRC_SOHU),
    ("妙仪", "楚辞", "九叹", SRC_SOHU),
    ("以淑", "诗经", "陈风·东门之池", SRC_SOHU),
    ("维祺", "诗经", "大雅·行苇", SRC_SOHU),
    ("月兮", "诗经", "王风·采葛", SRC_SOHU),
    ("容与", "楚辞", "九歌·湘夫人", SRC_SOHU),
    ("乐仪", "诗经", "小雅·菁菁者莪", SRC_SOHU),
    ("采薇", "诗经", "小雅·采薇", SRC_SOHU),
    ("鹿鸣", "诗经", "小雅·鹿鸣", SRC_SOHU),
    ("子宜", "诗经", "大雅·假乐", SRC_SOHU),
    ("穆清", "诗经", "大雅·烝民", SRC_SOHU),
    ("扶疏", "楚辞", "—", SRC_SOHU),
    ("少甫", "其他", "杜甫诗", SRC_SOHU),
    ("鹤鸣", "诗经", "小雅·鹤鸣", SRC_SOHU),
    ("维则", "诗经", "大雅·抑", SRC_SOHU),
    ("昭灵", "楚辞", "—", SRC_SOHU),
    ("轻举", "楚辞", "远游", SRC_SOHU),
    ("至曙", "楚辞", "—", SRC_SOHU),
    ("知秋", "其他", "成语「一叶知秋」", SRC_SOHU),
    ("宇泰", "楚辞", "—", SRC_SOHU),
    ("云浮", "楚辞", "—", SRC_SOHU),
    ("晴川", "楚辞", "—", SRC_SOHU),
    ("长勤", "楚辞", "—", SRC_SOHU),
    ("所由", "楚辞", "—", SRC_SOHU),
    ("骏飞", "诗经", "—", SRC_SOHU),
    ("纯熙", "诗经", "周颂·酌", SRC_SHT),
    ("令仪", "诗经", "小雅·湛露", SRC_SHT),
    ("南乔", "诗经", "周南·汉广", SRC_SHT),
    ("柔嘉", "诗经", "大雅·抑", SRC_SHT),
    ("子衿", "诗经", "郑风·子衿", SRC_SHT),
    ("荟蔚", "诗经", "曹风·候人", SRC_SHT),
    ("甘棠", "诗经", "召南·甘棠", SRC_SHT),
    ("美清", "诗经", "齐风·猗嗟", SRC_SHT),
    ("乔木", "诗经", "小雅·伐木", SRC_SHT),
    ("攸宁", "诗经", "小雅·斯干", SRC_SHT),
    ("雨霏", "诗经", "邶风·北风", SRC_SHT),
    ("依依", "诗经", "小雅·采薇", SRC_RRD),
    ("霏霏", "诗经", "小雅·采薇", SRC_RRD),
    ("燕绥", "诗经", "小雅·南有嘉鱼", SRC_RRD),
    ("骏德", "诗经", "小雅·雨无正", SRC_RRD),
    ("翰飞", "诗经", "小雅·小宛", SRC_RRD),
    ("英英", "诗经", "小雅·白华", SRC_RRD),
    ("维桢", "诗经", "大雅·文王", SRC_RRD),
    ("缉熙", "诗经", "大雅·文王", SRC_RRD),
    ("静嘉", "诗经", "大雅·既醉", SRC_RRD),
    ("柔惠", "诗经", "大雅·崧高", SRC_RRD),
    ("德纯", "诗经", "周颂·维天之命", SRC_RRD),
    ("振鹭", "诗经", "周颂·振鹭", SRC_RRD),
    ("和铃", "诗经", "周颂·载见", SRC_RRD),
    ("馨宁", "诗经", "周颂·载芟", SRC_RRD),
    ("望舒", "楚辞", "离骚", SRC_RRD),
    ("云旗", "楚辞", "离骚", SRC_RRD),
    ("青云", "楚辞", "九歌·东君", SRC_RRD),
    ("飞扬", "楚辞", "九歌·河伯", SRC_RRD),
    ("宜修", "楚辞", "九歌·湘君", SRC_RRD),
    ("陶陶", "诗经", "王风·君子阳阳", SRC_RRD),
    ("佩玉", "诗经", "卫风·竹竿", SRC_RRD),
    ("佩玖", "诗经", "王风·丘中有麻", SRC_RRD),
    ("子佩", "诗经", "郑风·子衿", SRC_RRD),
    ("零露", "诗经", "郑风·野有蔓草", SRC_RRD),
    ("婉如", "诗经", "郑风·野有蔓草", SRC_RRD),
    ("琼华", "诗经", "齐风·著", SRC_RRD),
    ("如英", "诗经", "魏风·汾沮洳", SRC_RRD),
    ("清猗", "诗经", "魏风·伐檀", SRC_RRD),
    ("菁菁", "诗经", "唐风·杕杜", SRC_RRD),
    ("采苓", "诗经", "唐风·采苓", SRC_RRD),
    ("渥丹", "诗经", "秦风·终南", SRC_RRD),
    ("楚楚", "诗经", "曹风·蜉蝣", SRC_RRD),
    ("如雪", "诗经", "曹风·蜉蝣", SRC_RRD),
    ("修能", "楚辞", "离骚", SRC_RRD),
    ("曼路", "楚辞", "离骚", SRC_RRD),
    ("陆离", "楚辞", "离骚", SRC_RRD),
    ("珵美", "楚辞", "离骚", SRC_RRD),
    ("璆鸣", "楚辞", "九歌·东皇太一", SRC_RRD),
    ("思成", "诗经", "商颂·那", SRC_RRD),
    ("呦呦", "诗经", "小雅·鹿鸣", SRC_RRD),
]


def main():
    pool = {}
    with open(os.path.join(DATA, "taste.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            pool[r["字"]] = int(r.get("雅度") or 3)

    out_csv = os.path.join(DATA, "ya_names.csv")
    usable, dropped = [], []
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["名", "类", "篇名", "来源", "可用", "雅度均"])
        seen = set()
        for n, kind, chap, src in ROWS:
            if n in seen or len(n) != 2:
                continue
            seen.add(n)
            ok = n[0] in pool and n[1] in pool
            taste = round((pool.get(n[0], 3) + pool.get(n[1], 3)) / 2, 2)
            w.writerow([n, kind, chap, src, "1" if ok else "0", taste])
            (usable if ok else dropped).append((n, kind, chap))

    js = ["/* P163 雅名库：只收字都在名池里的成品名（%d 条），来源是公开诗经/楚辞整理页。" % len(usable),
          "   与枚举出来的名字同一个尺子排序，不额外加分。 */",
          "window.YA_NAMES = {v:\"p163\", names:["]
    js += ['  {n:"%s",k:"%s",c:"%s"},' % (n, k, c.replace('"', "")) for n, k, c in usable]
    js.append("]};")
    with open(os.path.join(WEB, "ya_names.js"), "w", encoding="utf-8") as f:
        f.write("\n".join(js) + "\n")
    print("雅名库：收录 %d 条，字都在名池可用 %d 条，落库 %d 条" % (len(seen), len(usable), len(dropped)))
    if dropped:
        print("取不到（字不在 1,223 字池）：" + " ".join(n for n, _, _ in dropped))


if __name__ == "__main__":
    main()
