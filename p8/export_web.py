# -*- coding: utf-8 -*-
"""导出纯前端数据集 web/data.js：S 精挑池 400 字 + 姓氏笔画 + 拼音声调表。"""
import csv, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from naming import nameable as n            # noqa: E402
from naming.strokes import strokes         # noqa: E402
from naming.rarity import freq, scarce     # noqa: E402

rows = {r["字"]: r for r in csv.DictReader(
    open(os.path.join(ROOT, "字义路成品表_V1.4_3590字.csv"), encoding="utf-8-sig"))}

POOL = sorted(n.S_POOL)

# 雅度 5 级（人工审美 v1，仅用于同分排序；未列出的按 3 级"稳妥"处理）
# 5=极雅（可直接做主名）4=雅（好用）3=稳妥 2=偏冷/偏物 1=弱（尽量不用）
V5 = set("兰妍妙妤妮姗姝姿娅娇娜娟娴婉婕婧婳婵婷媛嫣宁安宛容心忆念怀思怡恬悦惜惟惠愉意慈慕慧懿柔月梅樱欢欣玉玥珊珍珞珠珮琪琬琳琴琼瑄瑗瑛瑜瑞瑶瑾璇璐璟璧秀素紫羽舒艺芊芙芝芷芸若荷莲莹菁菡菲萱蓉蔚蕊蕙蕾薇蘅诗语诺雅雪霓霜霞露静韵颖香馥馨黛鸾清涵溪湘湄沁沐洁淑淳温燕爱爽晴晶曦晗晞暄曼晓景嘉如和君卓哲博昊明昭朗睿彦彧彬承敏斐轩逸远道阳靖鸿鹏鹤麒龙宇家宸宥康弘德志恒毅正立章端谦谨贤诚誉贞高黎秋程穆笑音辰迪遥")
V4 = set("元光凯南喜宽延建忱恩恭恺扬敬斓新昀昕昱晏晖晨智朝纪纯绍继维缇翔翼耀育舜航良芯芳苏苑苒莺蓝言谅谌赫越辉达风飞鸣雨霖顺颜阳望若懿忆念惟惠愉慕敏敬承斐昭晏晓晖晗晞晨晴暄曦曼朗朝歌正永泰浩海润温然熙煌爽环玺玮玫玹瑛琦瑄璎玛坪玥珈琴琼瑞瑟璧睿秋穗立端笑素紫舒誉贞越辉辰迪遥鉴锦铭锐锋隆雁雍雨霞靖音颖颜香鸣黎齐")
V2 = set("杉松柏桂棠森椿楠桐梓梨桃菱萍蓁茂荃荣莱薏蔓汀沅洺涛涟涧渝源瀛灏煌玖珀珂珈珉珩琅琛璋璘璞璨钊钧铭铮锋锐锡锦镇跃驰遂起顾顺齐默笃恕恂恪悌敬雍雄昆昶暐旸棋棋榛樟橙篁箫笙策穗稚秉纬缙祺祺璁瑧玹玺玮玫瓒瓒")
V1 = set("棣榛樟橙篁箫笙策穗稚秉纬缙玖珀珉珩琅璘璨瑧璁暐铿锜镐铂镇鉴遂逍溯滋滟灏骞驰骞默琪琪淞淞榛樟橙檀篁箫笙篁棹棹槚槚樾樾沚沚")
_ORDER = ("V5", "V4", "V2", "V1")
for _n in _ORDER:
    globals()[_n] = {c for c in globals()[_n] if c in n.S_POOL}
V2 -= V1          # 冲突时以更差的一档为准（保守）


def taste_of(ch: str) -> int:
    if ch in V1: return 1
    if ch in V2: return 2
    if ch in V4: return 4
    if ch in V5: return 5
    return 3
TIER = {ch: taste_of(ch) for ch in n.S_POOL}

rows = {r["字"]: r for r in csv.DictReader(
    open(os.path.join(ROOT, "字义路成品表_V1.4_3590字.csv"), encoding="utf-8-sig"))}

POOL = sorted(n.S_POOL)

# 雅度（人工审美 v0，仅用于同分排序）：3=雅正上选，2=稳妥可用，1=偏冷/偏器物
chars = []
for ch in POOL:
    r = rows.get(ch)
    if not r:
        continue
    chars.append({
        "c": ch, "p": r["拼音"], "w": r["五行值"], "g": r["置信档"],
        "kx": int(r["康熙笔画"] or 0), "cn": int(r["简体笔画"] or 0),
        "f": freq(ch), "s": round(scarce(ch), 3),
        "y": r["音韵五行"], "v": r["五音"], "j": r["粤拼"],
        "b": ((r["依据"] or "")[:58] + ("…" if len(r["依据"] or "") > 58 else "")), "t": TIER.get(ch, 3),
    })

# 姓氏：常见单姓 + 复姓（取表内笔画；表外的不导出，前端会给提示）
SINGLE = ("李王张刘陈杨黄赵吴周徐孙马朱胡林郭何高罗郑梁谢宋唐许韩冯邓曹彭曾萧田董袁潘于蒋蔡余杜"
          "叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方邹熊白孟秦邱侯江尹薛闫段雷黎史龙陶贺"
          "顾毛郝龚邵万钱严覃武戴莫孔向汤常温康施文牛樊葛邢安齐易乔伍庞颜倪庄聂章鲁岳翟殷詹申欧耿"
          "关兰焦俞左柳甘祝包宁尚符舒阮柯纪梅童凌毕单季裴霍涂成苗谷盛曲翁冉骆蓝路游辛靳管柴蒙鲍华"
          "喻祁蒲房滕屈饶解牟艾尤阳时穆农司卓古吉缪简车项连芦麦褚娄窦戚岑景党宫费卜冷晏席卫米柏宗"
          "瞿桂全佟应臧闵苟邬边卞姬师和仇栾隋商刁沙荣巫寇桑郎甄丛仲虞敖巩明佘池查麻苑迟邝")
COMPOUND = ("欧阳 太史 端木 上官 司马 东方 独孤 南宫 万俟 闻人 夏侯 诸葛 尉迟 公羊 赫连 澹台 皇甫 "
            "宗政 濮阳 公冶 太叔 申屠 公孙 慕容 仲孙 钟离 长孙 宇文 司徒 鲜于 司空 闾丘 子车 亓官 "
            "司寇 巫马 公西 颛孙 壤驷 公良 漆雕 乐正 宰父 谷梁 拓跋 夹谷 轩辕 令狐 段干 百里 呼延 "
            "东郭 南门 羊舌 微生 梁丘 左丘 西门 第五 公乘 东里 仲长").split()

surnames, surname_char, missing = {}, {}, []
for s in list(SINGLE) + COMPOUND:
    per = [(c, strokes(c, "kx"), strokes(c, "cn")) for c in s]
    for c, kx, cn in per:
        if kx and cn:
            surname_char[c] = [kx, cn]
    if all(kx and cn for _, kx, cn in per):
        surnames[s] = [sum(x[1] for x in per), sum(x[2] for x in per)]
    else:
        missing.append(s)

from naming.gender import FEM, MASC           # noqa: E402
from naming.taboo import BAD_PINYIN, SURNAME_PY, POLYPHONES   # noqa: E402
data = {"meta": {"ver": "web-0.1", "pool": len(chars), "surname": len(surnames),
                 "weights": {"element": 0.45, "coverage": 0.15, "phonetic": 0.13,
                             "quality": 0.08, "shape": 0.07, "dialect": 0.03,
                             "style": 0.05, "rarity": 0.04}},
        "surnamePy": {k: v for k, v in ((r["字"], r["拼音"]) for r in rows.values()) if k in set("".join(list(SINGLE) + COMPOUND))},
        "taboo": dict(sorted(BAD_PINYIN.items(), key=lambda kv: -len(kv[0]))),
        "surnameBase": SURNAME_PY,
        "poly": sorted(c for c in POLYPHONES if c in POOL),
        "chars": chars, "surnames": surnames, "surnameChar": surname_char,
        "fem": sorted(c for c in FEM if c in POOL),
        "masc": sorted(c for c in MASC if c in POOL)}
os.makedirs(os.path.join(ROOT, "web"), exist_ok=True)
p = os.path.join(ROOT, "web/data.js")
with open(p, "w", encoding="utf-8") as f:
    f.write("window.DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
print("导出", p, round(os.path.getsize(p) / 1024, 1), "KB｜字", len(chars), "｜姓", len(surnames),
      "｜缺笔画姓", "".join(missing))
