# -*- coding: utf-8 -*-
"""禁忌层 v2：姓名连读谐音负面词、多音字、常见姓氏读音。

设计原则：
- 只拦「多音节成词」的谐音（≥5 字母），单音节一律不拦，避免把 思(si)、诗(shi) 误判；
- 命中即整名剔除，不做降权，因为这类名字一旦叫出去就是社交伤害；
- 多音字不剔除，只标注，交给家长确认读音。
"""
from __future__ import annotations
from typing import List, Tuple

# 去声调拼音 → 负面词（用于姓+名整串子串匹配）
BAD_PINYIN = {
    "wude": "无德", "wuneng": "无能", "wulai": "无赖", "wuyong": "无用",
    "wuqing": "无情", "wugui": "乌龟", "wangba": "王八", "wangbadan": "王八蛋",
    "fantong": "饭桶", "fanjian": "犯贱", "duziteng": "肚子疼",
    "shizhenxiang": "屎真香", "zhuyiqun": "猪一群", "zhuweiba": "猪尾巴",
    "qinshousheng": "禽兽生", "shenjingbing": "神经病", "xiajianren": "下贱人",
    "taorenyan": "讨人厌", "xialiu": "下流", "shikelang": "屎壳郎",
    "laiyuejing": "来月经", "yangwei": "阳痿", "daomei": "倒霉", "goushi": "狗屎",
    "bensandan": "笨鸡蛋", "shabi": "傻逼", "biyan": "闭眼", "duzi": "肚子",
}

# 常见姓氏读音（字库缺该姓时用于谐音校验；不在表内则跳过校验并提示）
SURNAME_PY = {
    "张": "zhang", "王": "wang", "李": "li", "赵": "zhao", "陈": "chen", "刘": "liu",
    "杨": "yang", "黄": "huang", "周": "zhou", "吴": "wu", "徐": "xu", "孙": "sun",
    "胡": "hu", "朱": "zhu", "高": "gao", "林": "lin", "何": "he", "郭": "guo",
    "马": "ma", "罗": "luo", "梁": "liang", "宋": "song", "郑": "zheng",
    "谢": "xie", "韩": "han", "唐": "tang", "冯": "feng", "于": "yu", "董": "dong",
    "萧": "xiao", "肖": "xiao", "程": "cheng", "曹": "cao", "袁": "yuan",
    "邓": "deng", "许": "xu", "傅": "fu", "沈": "shen", "曾": "zeng", "彭": "peng",
    "吕": "lv", "苏": "su", "卢": "lu", "蒋": "jiang", "蔡": "cai", "贾": "jia",
    "丁": "ding", "魏": "wei", "薛": "xue", "叶": "ye", "阎": "yan", "余": "yu",
    "潘": "pan", "杜": "du", "戴": "dai", "夏": "xia", "钟": "zhong",
    "汪": "wang", "田": "tian", "任": "ren", "姜": "jiang", "范": "fan",
    "方": "fang", "石": "shi", "姚": "yao", "谭": "tan", "廖": "liao",
    "邹": "zou", "熊": "xiong", "金": "jin", "陆": "lu", "郝": "hao", "孔": "kong",
    "白": "bai", "崔": "cui", "康": "kang", "毛": "mao", "邱": "qiu", "秦": "qin",
    "江": "jiang", "史": "shi", "顾": "gu", "侯": "hou", "邵": "shao",
    "孟": "meng", "龙": "long", "万": "wan", "段": "duan", "雷": "lei",
    "钱": "qian", "汤": "tang", "尹": "yin", "黎": "li", "易": "yi", "常": "chang",
    "武": "wu", "乔": "qiao", "贺": "he", "赖": "lai", "龚": "gong", "文": "wen",
    "庞": "pang", "樊": "fan", "兰": "lan", "殷": "yin", "施": "shi", "陶": "tao",
    "洪": "hong", "翟": "zhai", "安": "an", "颜": "yan", "倪": "ni", "严": "yan",
    "牛": "niu", "温": "wen", "季": "ji", "俞": "yu", "章": "zhang", "鲁": "lu",
    "葛": "ge", "伍": "wu", "韦": "wei", "申": "shen", "尤": "you", "毕": "bi",
    "聂": "nie", "焦": "jiao", "向": "xiang", "柳": "liu", "邢": "xing",
    "路": "lu", "岳": "yue", "齐": "qi", "梅": "mei", "莫": "mo", "庄": "zhuang",
    "辛": "xin", "管": "guan", "祝": "zhu", "左": "zuo", "涂": "tu", "谷": "gu",
    "祁": "qi", "时": "shi", "舒": "shu", "耿": "geng", "卜": "bu", "詹": "zhan",
    "关": "guan", "苗": "miao", "凌": "ling", "费": "fei", "纪": "ji",
    "靳": "jin", "盛": "sheng", "童": "tong", "欧": "ou", "甄": "zhen",
    "项": "xiang", "曲": "qu", "成": "cheng", "游": "you", "阳": "yang",
    "裴": "pei", "席": "xi", "卫": "wei", "查": "zha", "屈": "qu", "鲍": "bao",
    "覃": "qin", "霍": "huo", "翁": "weng", "隋": "sui", "植": "zhi", "甘": "gan",
    "景": "jing", "薄": "bo", "包": "bao", "司": "si", "柏": "bai", "宁": "ning",
    "柯": "ke", "阮": "ruan", "桂": "gui", "闵": "min", "卓": "zhuo",
}


# P137：81 个复姓的去调拼音（由 naming/data/surname_py.csv 生成，逐条读音依据见该表）
COMPOUND_PY = {
    "万俟": "moqi",
    "上官": "shangguan",
    "东宫": "donggong",
    "东方": "dongfang",
    "东郭": "dongguo",
    "东里": "dongli",
    "乐正": "yuezheng",
    "亓官": "qiguan",
    "令狐": "linghu",
    "仲孙": "zhongsun",
    "仲长": "zhongchang",
    "公上": "gongshang",
    "公乘": "gongcheng",
    "公仪": "gongyi",
    "公仲": "gongzhong",
    "公伯": "gongbo",
    "公冶": "gongye",
    "公坚": "gongjian",
    "公孙": "gongsun",
    "公山": "gongshan",
    "公户": "gonghu",
    "公玉": "gongyu",
    "公皙": "gongxi",
    "公祖": "gongzu",
    "公羊": "gongyang",
    "公良": "gongliang",
    "公西": "gongxi",
    "公门": "gongmen",
    "南宫": "nangong",
    "南荣": "nanrong",
    "南门": "nanmen",
    "即墨": "jimo",
    "司寇": "sikou",
    "司徒": "situ",
    "司空": "sikong",
    "司马": "sima",
    "呼延": "huyan",
    "壤驷": "rangsi",
    "夏侯": "xiahou",
    "太叔": "taishu",
    "太史": "taishi",
    "夹谷": "jiagu",
    "子书": "zishu",
    "子桑": "zisang",
    "子车": "ziju",
    "宇文": "yuwen",
    "宗政": "zongzheng",
    "宰父": "zaifu",
    "尉迟": "yuchi",
    "左丘": "zuoqiu",
    "巫马": "wuma",
    "微生": "weisheng",
    "慕容": "murong",
    "拓跋": "tuoba",
    "梁丘": "liangqiu",
    "欧阳": "ouyang",
    "段干": "duangan",
    "漆雕": "qidiao",
    "澹台": "tantai",
    "濮阳": "puyang",
    "独孤": "dugu",
    "申屠": "shentu",
    "百里": "baili",
    "皇甫": "huangfu",
    "端木": "duanmu",
    "第五": "diwu",
    "羊舌": "yangshe",
    "褚师": "chushi",
    "西门": "ximen",
    "诸葛": "zhuge",
    "谷梁": "guliang",
    "贯丘": "guanqiu",
    "赫连": "helian",
    "轩辕": "xuanyuan",
    "达奚": "daxi",
    "钟离": "zhongli",
    "长孙": "zhangsun",
    "闻人": "wenren",
    "闾丘": "luqiu",
    "颛孙": "zhuansun",
    "鲜于": "xianyu",
}

# 取名常见多音字（只提示，不剔除）
POLYPHONES = set("乐行重朝长为与曾查解单仇区华都还监将校降教结干更给数相省似率说调提系兴应载正只中种占太少当传处都分否干更供冠汗号会济假间见降觉禁尽看空论蒙难宁泡妻奇强切亲任散丧扫色塞刹善少舍盛识属术数衰熟宿汤提调通吐屯瓦为文系鲜相校行省削血咽燕应佣予语与育员约晕载脏咋择扎粘占张折正症之只中重着仔")

_GIVEN_SPLIT = None


def _base(c) -> str:
    """去声调拼音（Char 用 initial+final 表达）。"""
    return getattr(c, "base", "") or (c.initial + c.final)


def surname_pinyin(surname: str, lib=None) -> Tuple[str, str]:
    """返回 (拼音去调, 来源说明)。复姓表优先，其次字库，最后常见姓氏表。

    P137：此前只取 surname[-1]（姓末字），复姓「欧阳」只拼出 yang，谐音校验丢了首字。
    """
    if not surname:
        return "", "无姓"
    s = surname.strip()
    if s in COMPOUND_PY:                     # 复姓整串（81 条，逐条读音依据见 surname_py.csv）
        return COMPOUND_PY[s], "复姓表"
    out, srcs = [], []
    for ch in s:
        got = ""
        if lib is not None:
            c = lib.get(ch)
            if c and _base(c):
                got = _base(c)
                srcs.append("字库")
        if not got and ch in SURNAME_PY:
            got = SURNAME_PY[ch]
            srcs.append("姓氏表")
        if not got:
            srcs.append("缺")
        out.append(got)
    py = "".join(out)
    if not py:
        return "", "未收录（跳过谐音校验）"
    return py, "+".join(dict.fromkeys(srcs))


def homophone(surname: str, chars, lib=None) -> Tuple[bool, str]:
    """姓+名整串谐音校验。命中返回 (True, 说明)。"""
    py, src = surname_pinyin(surname, lib)
    if not py:
        return False, ""
    joined = py + "".join(_base(c) for c in chars)
    for bad, word in BAD_PINYIN.items():
        if bad in joined:
            return True, f"谐音「{word}」（{joined}）"
    return False, ""


def polyphone_notes(chars) -> List[str]:
    out = []
    for c in chars:
        if c.ch in POLYPHONES:
            out.append(f"{c.ch} 为多音字，请确认读音（本表取 {c.py}）")
    return out
