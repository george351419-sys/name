# -*- coding: utf-8 -*-
"""P23：从 Unihan kDefinition 派生「义类」，细化部首之外的一层语义分组。

用法：PYTHONPATH=. python3 work/p23/build_sem.py  →  naming/data/semclass.csv
输出字段：字,部首,义类,依据
"""
from __future__ import annotations
import csv, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 先匹配者胜；同一部首内按「具体 → 泛」排
RULES = {
    "水": [
        ("海天", ["sea", "ocean", "maritime", "vast water"]),
        ("波涛", ["wave", "billow", "surge", "tide", "torrent", "rapids", "surging", "ripple"]),
        ("清澄", ["clear", "pure", "clean water", "limpid", "transparent", "bright water"]),
        ("滋润", ["soak", "wet", "moist", "moisten", "enrich", "benefit", "blessing", "favor", "grace", "nourish"]),
        ("洗涤", ["bathe", "wash", "cleanse", "rinse", "shampoo"]),
        ("流泉", ["stream", "creek", "brook", "flow", "spring", "rill", "current", "gush"]),
        ("水边地景", ["shore", "bank", "islet", "island", "pool", "lake", "pond", "bay", "harbor",
                   "ford", "ferry", "marsh", "swamp", "shoal", "sandbar", "deep pool"]),
        ("江河专名", ["name of", "a river", "river in", "county", "prefecture", "alternate name"]),
        ("深广", ["deep", "profound", "abyss"]),
        ("治水", ["regulate", "govern", "control water", "dredge", "dam"]),
    ],
    "木": [
        ("楼阁建筑", ["house", "building", "tower", "pillar", "beam", "bridge", "rafter", "post", "hall",
                  "frame", "door", "window", "coffin"]),
        ("果木", ["fruit", "nut", "berry", "seed"]),
        ("树木", ["tree", "wood", "timber", "trunk", "branch", "forest"]),
        ("草木生长", ["sprout", "grow", "luxuriant", "flourish", "bud", "stem", "leaf"]),
        ("器物", ["vessel", "utensil", "tool", "cup", "bowl", "board", "table", "comb", "staff"]),
        ("柔韧", ["flexible", "supple", "soft", "pliable"]),
    ],
    "艹": [
        ("香草芳美", ["fragrant", "sweet-smelling", "aroma", "perfume", "orchid", "iris"]),
        ("花草", ["flower", "grass", "herb", "plant", "reed", "blossom", "petal", "vine", "moss", "fern"]),
        ("药茶", ["medicine", "drug", "tea", "remedy"]),
        ("蔬谷", ["vegetable", "grain", "bean", "melon", "cabbage", "radish"]),
        ("茂盛", ["luxuriant", "lush", "abundant", "thick growth"]),
    ],
    "玉": [
        ("玉饰佩", ["ring", "pendant", "ornament", "bracelet", "earring", "girdle", "tablet", "token"]),
        ("玉色光", ["color of jade", "luster", "glossy", "brilliant", "red jade", "green jade", "white jade"]),
        ("美玉", ["jade", "gem", "precious stone", "pearl", "jewel"]),
        ("玉声", ["sound of jade", "tinkling"]),
    ],
    "糸": [
        ("色彩", ["color", "purple", "red", "green", "blue", "crimson", "variegated", "dye"]),
        ("丝帛", ["silk", "thread", "cord", "cloth", "fabric", "net", "rope", "floss", "yarn", "weave"]),
        ("纺织动作", ["spin", "twist", "tie", "bind", "knot", "unravel", "continue"]),
        ("繁复", ["ornate", "complicated", "involved", "detailed"]),
    ],
    "日": [
        ("光明", ["bright", "light", "sunshine", "shine", "radiance", "glow", "dawn", "sun"]),
        ("时节", ["time", "season", "day", "morning", "evening", "night", "year", "period"]),
        ("晴暗", ["clear sky", "cloudy", "dark", "dim", "sunset", "twilight", "dusk"]),
        ("温暖", ["warm", "heat", "dry in the sun"]),
    ],
    "心": [
        ("德性", ["virtuous", "benevolent", "kind", "sincere", "honest", "respectful", "filial", "loyal"]),
        ("情志", ["feeling", "emotion", "joy", "sorrow", "anger", "desire", "love", "hate", "fear"]),
        ("思虑", ["think", "consider", "plan", "mind", "intend", "reflect", "remember"]),
        ("安舒", ["peaceful", "calm", "comfortable", "relaxed", "quiet"]),
    ],
    "女": [
        ("容貌美", ["beautiful", "pretty", "elegant", "graceful", "charming", "delicate"]),
        ("女德婉顺", ["gentle", "modest", "virtuous woman", "obedient", "refined"]),
        ("亲属称谓", ["wife", "mother", "sister", "aunt", "daughter", "concubine", "woman"]),
        ("女名", ["surname", "name of a woman", "maid"]),
    ],
    "人": [
        ("德行才俊", ["talented", "capable", "worthy", "wise", "excellent", "outstanding"]),
        ("人际关系", ["friend", "companion", "servant", "messenger", "person"]),
        ("仪态", ["posture", "appearance", "manner", "bearing"]),
    ],
    "宀": [
        ("安宁", ["peace", "safe", "quiet", "rest", "settle", "stable"]),
        ("居所", ["house", "room", "dwelling", "roof", "reside", "palace"]),
        ("宽广", ["wide", "spacious", "vast", "broad"]),
    ],
    "雨": [
        ("云霞", ["cloud", "rosy", "mist", "haze"]),
        ("雨雪", ["rain", "snow", "sleet", "drizzle"]),
        ("雷电气象", ["thunder", "lightning", "storm", "wind"]),
        ("润泽", ["moisten", "benefit", "grace", "favor", "bless"]),
        ("天色清明", ["clear", "bright", "fair weather"]),
    ],
    "山": [
        ("山形", ["mountain", "peak", "ridge", "cliff", "hill", "summit"]),
        ("高峻", ["high", "lofty", "steep", "towering"]),
        ("山谷水流", ["valley", "ravine", "gorge"]),
    ],
    "金": [
        ("金属器物", ["metal", "gold", "iron", "bronze", "spear", "sword", "knife", "vessel", "bell", "mirror", "coin"]),
        ("锋利", ["sharp", "pointed", "keen"]),
        ("金色光", ["golden", "bright metal"]),
    ],
    "火": [
        ("光热火性", ["fire", "flame", "blaze", "burn", "glow", "bright", "light"]),
        ("温暖", ["warm", "heat"]),
        ("烹煮", ["cook", "boil", "roast"]),
    ],
    "土": [
        ("土地城邑", ["earth", "soil", "land", "territory", "city", "wall", "fort"]),
        ("培厚", ["accumulate", "pile", "thick", "cultivate", "mound"]),
        ("平坦", ["flat", "level", "even"]),
    ],
    "石": [("石质", ["stone", "rock", "pebble", "mineral"])],
    "竹": [("竹木器", ["bamboo", "basket", "tube", "flute", "strip"]), ("简册", ["book", "record", "document", "letter"])],
    "口": [("言语", ["speak", "say", "word", "call", "shout", "sing", "recite", "laugh"]), ("器物口", ["mouth", "opening", "vessel"])],
    "王": [("美玉", ["jade", "gem", "king"])],
    "页": [("头面", ["head", "face", "forehead"]), ("容貌", ["appearance", "looks"])],
    "目": [("眼目", ["eye", "look", "see", "gaze"]), ("明察", ["clear", "insight", "perceive"])],
    "走": [("行走", ["walk", "go", "run", "travel", "pace"]), ("超越", ["exceed", "surpass", "transcend"])],
    "辵": [("行走", ["walk", "go", "journey", "travel", "advance"]), ("遭遇", ["meet", "encounter", "pass"])],
    "言": [("言语", ["speak", "say", "word", "speech", "praise", "discuss"]), ("诚信", ["sincere", "trust", "honest"])],
    "示": [("福禄", ["blessing", "happiness", "good fortune", "luck"]), ("祭祀", ["sacrifice", "rite", "worship", "altar"])],
    "邑": [("城邑", ["city", "town", "district", "state", "county"])],
    "冫": [("寒冽", ["ice", "cold", "freeze", "chill", "frozen"])],
    "舟": [("舟行", ["boat", "ship", "vessel", "sail", "raft"])],
    "黑": [("文墨", ["ink", "black", "dark", "dye"])],
    "巛": [("江河专名", ["river", "stream", "waterway"])],
    "攴": [("文教", ["strike", "tap", "govern", "teach", "respect", "arrange"])],
    "广": [("居所", ["house", "building", "broad", "wide", "shelter"])],
    "尸": [("居所", ["house", "dwelling", "reside", "body"])],
    "穴": [("居所", ["cave", "hole", "dwelling", "nest"])],
    "禾": [("禾谷", ["grain", "rice", "millet", "crop", "harvest", "ear of grain"])],
    "衣": [("衣饰", ["clothes", "garment", "robe", "dress", "sleeve"])],
    "食": [("饮食", ["eat", "food", "feed", "meal"]), ("滋养", ["nourish", "raise"])],
    "肉": [("形躯", ["flesh", "body", "fat", "organ"])],
    "骨": [("形躯", ["bone", "skeleton"])],
    "页": [("头面", ["head", "face", "forehead"]), ("容貌", ["appearance", "looks"])],
    "阜": [("地势", ["mound", "hill", "slope", "bank", "height"]), ("升降", ["rise", "descend", "fall"])],
}

# 人工点名：覆盖规则误判（多为 S 层高频字，先保证家长最常看到的那批对得上）
PATCH = {
    "涵": "滋润", "润": "滋润", "泽": "滋润", "湛": "清澄", "清": "清澄", "澄": "清澄",
    "澈": "清澄", "洁": "清澄", "净": "清澄", "淑": "清澄",
    "沐": "洗涤", "涤": "洗涤", "濯": "洗涤", "浴": "洗涤",
    "海": "海天", "浩": "海天", "洋": "海天", "汪": "海天", "淼": "海天",
    "波": "波涛", "澜": "波涛", "涛": "波涛", "潮": "波涛", "湃": "波涛", "汐": "波涛",
    "溪": "流泉", "泉": "流泉", "涓": "流泉", "流": "流泉", "涟": "流泉", "漪": "流泉", "溪": "流泉",
    "湘": "江河专名", "江": "江河专名", "河": "江河专名", "汉": "江河专名", "洛": "江河专名",
    "淮": "江河专名", "沪": "江河专名", "渭": "江河专名",
    "洲": "水边地景", "浦": "水边地景", "潭": "水边地景", "湖": "水边地景", "湾": "水边地景",
    "津": "水边地景", "渡": "水边地景", "浔": "水边地景",
    "深": "深广", "永": "深广", "长": "深广",
    "林": "树木", "森": "树木", "桐": "树木", "楠": "树木", "柏": "树木", "松": "树木",
    "柯": "树木", "桓": "树木", "桢": "树木", "楷": "树木",
    "楚": "草木生长", "荣": "草木生长", "茂": "草木生长", "蔚": "草木生长", "芊": "草木生长",
    "楼": "楼阁建筑", "栋": "楼阁建筑", "梁": "楼阁建筑", "栋": "楼阁建筑", "楹": "楼阁建筑",
    "萱": "花草", "芷": "香草芳美", "蕙": "香草芳美", "兰": "香草芳美", "芳": "香草芳美",
    "芬": "香草芳美", "馨": "香草芳美", "芸": "香草芳美", "苒": "香草芳美",
    "瑾": "美玉", "瑜": "美玉", "瑶": "美玉", "玥": "美玉", "珩": "美玉", "珂": "美玉",
    "璐": "美玉", "珊": "美玉", "璇": "美玉", "瑞": "美玉", "玮": "美玉", "琛": "美玉",
    "绮": "色彩", "绚": "色彩", "绯": "色彩", "素": "丝帛", "绫": "丝帛", "绢": "丝帛",
    "纱": "丝帛", "缨": "丝帛", "纶": "丝帛", "纪": "纺织动作", "维": "纺织动作", "绪": "纺织动作",
    "昕": "光明", "晗": "光明", "昭": "光明", "晖": "光明", "晟": "光明", "晨": "光明",
    "曦": "光明", "旭": "光明", "晏": "晴暗", "晴": "晴暗", "旸": "晴暗",
    "时": "时节", "旬": "时节", "晏": "晴暗",
    "怡": "安舒", "悦": "安舒", "恬": "安舒", "惬": "安舒", "愉": "安舒", "恺": "安舒",
    "慧": "思虑", "思": "思虑", "惟": "思虑", "念": "思虑", "悟": "思虑", "愉": "安舒",
    "德": "德性", "仁": "德性", "义": "德性", "礼": "德性", "信": "德性", "诚": "德性",
    "忠": "德性", "孝": "德性", "惠": "德性", "慈": "德性",
    "婉": "女德婉顺", "娴": "女德婉顺", "静": "女德婉顺", "淑": "清澄", "婉": "女德婉顺",
    "妍": "容貌美", "姝": "容貌美", "婷": "容貌美", "媛": "容貌美", "嫣": "容貌美",
    "婕": "容貌美", "妤": "容貌美", "娅": "容貌美", "姿": "容貌美",
    "宁": "安宁", "安": "安宁", "宥": "宽广", "宏": "宽广", "宇": "居所", "宸": "居所",
    "宜": "安宁", "宣": "宽广", "宽": "宽广",
    "霄": "云霞", "霞": "云霞", "云": "云霞", "雯": "云霞", "霁": "天色清明", "霖": "润泽", "霏": "雨雪",
    "峰": "山形", "岚": "山形", "峻": "高峻", "崇": "高峻", "岳": "山形", "嵘": "高峻",
    "铭": "金属器物", "钰": "美玉", "锋": "锋利", "锐": "锋利", "镜": "金属器物", "锦": "色彩",
    "烨": "光热火性", "煜": "光热火性", "熙": "光热火性", "焕": "光热火性", "炎": "光热火性",
    "培": "培厚", "坤": "土地城邑", "垚": "培厚", "城": "土地城邑",
    "磊": "石质", "砚": "石质", "碧": "玉色光",
    "竹": "竹木器", "笙": "竹木器", "笛": "竹木器", "箫": "竹木器", "简": "简册", "策": "简册",
    "言": "言语", "语": "言语", "诗": "言语", "谦": "诚信", "诺": "诚信",
    "福": "福禄", "祺": "福禄", "祐": "福禄", "禧": "福禄",
    "邦": "城邑", "都": "城邑", "郭": "城邑",
    "阳": "地势", "陆": "地势", "陵": "地势",
    "川": "江河专名", "墨": "文墨", "冰": "寒冽", "凌": "寒冽", "航": "舟行", "舟": "舟行",
    "竺": "竹木器", "笛": "竹木器", "笙": "竹木器", "箫": "竹木器",
    "禾": "禾谷", "稼": "禾谷", "穗": "禾谷", "秋": "禾谷", "程": "禾谷", "积": "禾谷",
    "衣": "衣饰", "裳": "衣饰", "袂": "衣饰", "襟": "衣饰", "袖": "衣饰",
    "谷": "禾谷", "米": "禾谷", "粟": "禾谷",
    "骨": "形躯", "肌": "形躯", "肩": "形躯", "肯": "形躯",
}


RAD_ALIAS = {"艸": "艹", "辵": "辶", "邑": "阝", "阜": "阝", "王": "玉"}


def key_of(ch: str, rad: str, defn: str) -> tuple[str, str]:
    rad = RAD_ALIAS.get(rad, rad)
    if ch in PATCH:
        return PATCH[ch], "patch"
    if not defn:
        return f"{rad}部·其它", "no-definition"
    low = defn.lower()
    for label, kws in RULES.get(rad, []):
        for kw in kws:
            if kw in low:
                return label, f"kw:{kw}"
    return (f"{rad}部·其它" if rad in RULES else f"{rad}部·泛"), "fallback"


def main() -> None:
    rad = {r["字"]: (r["部首号"], r["部首"]) for r in csv.DictReader(
        open(os.path.join(ROOT, "naming/data/radical.csv"), encoding="utf-8-sig"))}
    defs: dict[str, str] = {}
    src = "/tmp/unihan/Unihan_Readings.txt"
    if os.path.exists(src):
        for line in open(src, encoding="utf-8"):
            if line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3 or parts[1] != "kDefinition":
                continue
            ch = chr(int(parts[0][2:], 16))
            if ch in rad:
                defs[ch] = parts[2]
    out = os.path.join(ROOT, "naming/data/semclass.csv")
    rows, stat = [], {}
    for ch, (no, lab) in rad.items():
        k, how = key_of(ch, lab, defs.get(ch, ""))
        stat[how.split(":")[0]] = stat.get(how.split(":")[0], 0) + 1
        rows.append({"字": ch, "部首号": no, "部首": lab, "义类": k, "依据": how})
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["字", "部首号", "部首", "义类", "依据"])
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    c = Counter(r["义类"] for r in rows)
    print(f"写出 {len(rows)} 行 → {out}")
    print("来源", stat)
    print("前 20 义类", c.most_common(20))


if __name__ == "__main__":
    main()
