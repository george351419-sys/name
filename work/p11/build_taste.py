# -*- coding: utf-8 -*-
"""P11 雅度表扩表：从 397 字（S 池）扩到全部 1,223 字，并做二级复核。

雅度 5 级（只用于排序，不参与五行合规，不影响「能不能用」）：
  5 极雅  文言意象、常见于诗书名篇、无明显俗用
  4 雅    好用，意象清楚，稍逊
  3 稳妥  可用但平淡，或中性词
  2 偏冷/偏物  器物、动物、生僻、地名、太直白的抽象词
  1 弱    工具/身体/日用俗物/纯动作，尽量不用

来源标注：
  human-v1 早前对 S 池 397 字的人工审美标注
  human-v2 本轮对 A/B 层 826 字逐字判定
  rule     两级都没覆盖时的兜底（按层给 3/2）
"""
import csv, json, os, re
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

# ---------- 1. 旧版 S 池标注（从 export_web.py 的四个集合里取） ----------
src = open("work/p8/export_web.py", encoding="utf-8").read()
def grab(name):
    m = re.search(name + r"\s*=\s*set\(\"([^\"]*)\"\)", src)
    assert m, name
    return list(m.group(1))          # 这些集合是连写字符串，逐字拆

V5, V4, V2, V1 = (set(grab(n)) for n in ("V5", "V4", "V2", "V1"))

# ---------- 2. 本轮对 A/B 层逐字判定 ----------
# 格式："字:级"，空格分隔；同一字只出现一次
N5 = """竹 咏 芃 岫 书 云 仁 冰 墨 夏 夕 天 岚 星 映 春 翠 澹 岚""".split()
N5 = list(dict.fromkeys(N5))
N4 = """
笛 姮 渚 楹 鹄 咏 乐 菊 颐 修 佩 旻 乔 溢 凤 淡 葳 丹 沚 柳 皎 皓 瑰 砚
碧 祉 祎 祥 祺 禧 荇 藻 采 韬 畅 □ 书 初 凌 凛 凝 叶 幽 彤 岱 岳 峻 巍
冬 林 梵 浣 浚 泊 炯 循 简 笺 舞 舟 绘 缘 绵 苍 苔 萼 衡 仪 仲 伊 佑 依
恩 恪 悌 恂 忱 恭 愷 祜 祚 瑞 璋 璟 耦 既 曙 沚 溢 淮 溱 攸 佳 珪 岫 娑
""".split()
N4 = list(dict.fromkeys(N4))
N3 = """
懋 虞 深 悟 溶 唯 玟 菊 蝶 严 子 集 渐 成 娑 颍 雾 勤 暖 敦 汉 虹 花 华
蔷 洄 芬 柯 融 慎 锺 江 觉 知 溱 攸 佳 淮 珪 妩 沚 丞 丰 义 予 亭 仪 仲
伊 佑 依 俊 信 健 允 仕 儒 典 冠 净 凌 凝 函 初 厚 古 吉 启 喻 嗣 垚 境
均 培 堪 坦 坪 夏 天 学 宏 定 宝 寿 尊 尔 尚 尧 季 居 山 岑 岱 岳 峨 峰
峻 崇 崧 巍 川 帆 平 幽 庭 廉 廷 彤 循 忠 时 旷 昔 春 林 果 枝 格 桓 桦
梁 植 榭 檐 武 殷 水 沈 泊 波 济 浚 浠 浣 洪 流 滨 漫 潜 潭 潮 澹 灼 炎
炯 照 玄 理 琉 瑚 瑰 璠 晋 盈 真 白 皓 畅 疆 皎 睦 磊 磐 礼 祉 祎 祐 祚
祜 祥 祺 福 禧 稷 笺 简 篇 精 絮 繁 纳 绵 绘 缘 翠 肃 舞 舟 苍 苔 苗 荆
荇 萼 蒙 蒲 薄 藤 藻 衍 衡 谱 豫 贺 赐 邦 醇 银 钟 镜 闻 驿 鲸 鹿 麓 鼎
遵 从 众 □ 元 光 南 和
""".split()
N3 = list(dict.fromkeys(N3))
N2 = """
飘 笛 珰 箐 愿 湖 渡 槐 湾 渔 焰 峤 亦 玛 满 渤 曙 雷 滇 涞 丽 东 标 慰
捷 鹊 峣 澧 蝉 丁 万 丘 业 丛 丝 久 亨 享 京 亿 俞 兆 全 呈 商 园 圭 垣
堂 壮 夜 大 姜 孟 宝 定 寿 尉 尹 屏 屿 岐 岩 岭 峙 嵋 巧 广 庄 庆 师 幸
弥 弦 归 彩 征 律 徐 徽 恢 斋 旷 昙 暮 朔 朱 朴 朵 杏 杞 杜 涌 杨 杭 杰
析 栗 桥 桦 梁 檐 武 殷 汪 沈 沫 波 济 浚 浠 洪 流 漠 漫 潜 潭 潮 濂 濡
灼 炎 照 爵 牧 理 琉 瑚 璠 瓒 甘 甫 申 画 疆 盛 益 直 眉 真 眷 睦 研 砥
硕 磊 磐 祐 禅 福 禹 稷 篇 精 絮 繁 纳 纤 绚 绵 缘 艾 苗 荆 萼 蒙 蒲 薄
藤 衍 裕 裔 观 规 谱 豫 贺 赐 辞 辨 逊 进 醇 银 钟 镜 闻 驿 魁 鲜 鲸 鹿
麓 鼎 于 万
""".split()
N2 = list(dict.fromkeys(N2))
N1 = """
潘 路 鹰 港 蛟 警 柿 箭 勇 通 戚 柱 房 扇 支 虎 榜 拔 染 纸 柬 球 崚 崟
户 播 栋 政 谭 冯 拳 栏 戈 渠 飘
三 与 丑 专 且 乃 习 乡 二 五 井 亲 今 仕 休 似 位 先 兑 公 其 册 军 农
决 况 准 刊 划 创 刻 北 十 午 卢 印 卷 厦 参 及 双 台 吕 吻 味 固 圃 场
坊 坛 坝 坡 型 垒 埃 城 域 基 堡 堤 堰 塑 塔 塘 墩 壁 壤 契 始 实 审 室
宾 密 察 封 就 尾 层 岗 岛 岸 峡 崖 嶙 州 巨 已 巳 巾 布 帐 帖 帘 帜 帝
席 幅 幡 庐 库 府 庞 度 廊 式 引 弧 强 录 彝 彪 往 径 教 敞 斗 料 方 旅
旗 既 旺 晁 曲 曹 服 未 术 杆 材 束 条 来 杯 板 构 枕 枢 架 柄 校 株 样
核 根 框 案 档 桨 梯 梳 检 棉 棕 棚 椒 楼 樊 模 殿 毕 汪 池 汤 沔 沪 河
治 沽 浅 浑 浙 浮 涅 派 活 洒 滩 演 漩 炉 炙 炬 炼 烈 燃 熏 熔 片 牌 独
狮 猛 现 班 瑕 瑙 瓒 瓜 瓣 瓶 生 田 由 甲 甸 界 百 皇 盘 盟 盾 省 睛 矫
石 础 确 碑 礁 社 祝 积 稳 稻 稿 窗 窦 竿 符 筑 筒 筛 筹 签 箱 篮 籍 米
粉 粒 粟 粮 索 紧 红 约 纱 纲 纹 纺 纽 线 练 组 细 织 终 绒 结 统 绳 综
绿 缎 缓 编 羊 羌 耕 耻 胃 舍 舵 船 艇 节 芒 芽 苕 茅 茶 茸 草 荡 菌 萝
营 葛 蒂 蓄 蓬 薪 藩 行 衢 衣 补 表 衫 衬 袖 装 西 视 角 詹 让 识 词 课
豆 豹 貌 贝 质 贯 资 赤 踪 轨 轮 轻 辅 辛 辫 边 还 途 邑 邱 邺 郊 郡 醒
重 针 钗 钢 钻 铁 铸 键 镶 闲 阁 阔 阙 阜 阶 陆 陇 陵 隼 雕 韦 饶 馆 首
马 驼 骄 骆 骤 鲤 鳌 麦 麻 黄 鼓
""".split()
N1 = list(dict.fromkeys(N1))



NEW, dup = {}, []
for lvl, lst in ((5, N5), (4, N4), (3, N3), (2, N2), (1, N1)):
    for ch in lst:
        if not ch or ch == "□":
            continue
        if ch in NEW:
            dup.append((ch, NEW[ch], lvl))
            continue
        NEW[ch] = lvl
if dup:
    print("同字多级（取高不取低）：", " ".join(f"{c}{a}/{b}" for c, a, b in dup))

# 兜底字（上一轮未覆盖的 71 字）逐字补判
PATCH = """孝3 宪3 屾2 戎1 昌3 晟4 桑3 楚5 汝3 沙1 泉4 泽5 洛3 津3 洲2 涓2 淇4 添3
渊4 滢3 潇4 澄4 澜4 澳1 珏3 琤2 禾3 筠4 筱4 绛3 绯2 芮3 萧3 详1 谐1 轶2 铃2 之2
九1 亮1 优2 伟1 俏2 兮3 养2 冈2 冲2 冶2 凉2 刚1 利1 剑2 匡2 千2 升2 协2 国1 坚2
寒3 沉1 涔2 涘1 濮1 畔2 胤2 落2 衷2 金2 长2 陶2 震1"""
for tok in PATCH.split():
    NEW[tok[:-1]] = int(tok[-1])

# 二级复核后的人工微调（v1 把「美玉/常用名器」一刀切成 1，本轮上调）
TUNE = """琪4 笙3 箫3 策3 鉴3 镇2 骞3 驰3 默3 遂3 逍3 檀3 橙3 榛3 棣2 穗3 秉3 稚3
纬3 缙2 铂2 锜2 铿2 镐2 灏3 滟3 溯3 滋3 珉2 珩2 珀2 玖2 琅2 瑧2 璁2 璘2 璨3"""
for tok in TUNE.split():
    NEW[tok[:-1]] = int(tok[-1])




# ---------- 3. 合成全表 ----------
tiers = {r["字"]: r for r in csv.DictReader(open("naming/data/pool_tiers.csv", encoding="utf-8-sig"))}
POOL = list(tiers)

def old_taste(ch):
    if ch in V1: return 1
    if ch in V2: return 2
    if ch in V4: return 4
    if ch in V5: return 5
    return None

rows, src_stat = [], Counter()
conflict = []
for ch in POOL:
    t_old = old_taste(ch)
    t_new = NEW.get(ch)
    if t_old and t_new:
        if t_old != t_new:
            conflict.append((ch, t_old, t_new))
        lvl, s = t_new, "human-v1+v2"      # 一致时不算冲突
    elif t_old:
        lvl, s = t_old, "human-v1"
    elif t_new:
        lvl, s = t_new, "human-v2"
    else:
        lvl, s = (3 if tiers[ch]["层"] in "SA" else 2), "rule"
    src_stat[s] += 1
    rows.append({"字": ch, "原层": tiers[ch]["层"], "雅度": lvl, "来源": s})

# 复核没覆盖到的字
miss = [r["字"] for r in rows if r["来源"] == "rule"]

# ---------- 4. 层v2：由雅度反推（修掉「天/春/林/云被判器物」这类机械错误） ----------
for r in rows:
    t, o = r["雅度"], r["原层"]
    if t >= 4 or (o == "S" and t == 3):
        r["层v2"] = "S"          # 精挑：极雅/雅，或原精挑且稳妥
    elif t >= 2:
        r["层v2"] = "A"          # 可用：稳妥或偏物，仍是正经名用字
    else:
        r["层v2"] = "B"          # 慎用：雅度 1（工具/俗物/生僻）

# ---------- 5. 写 CSV ----------
with open("naming/data/taste.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["字", "原层", "层v2", "雅度", "来源"])
    w.writeheader()
    w.writerows(sorted(rows, key=lambda r: (-r["雅度"], r["字"])))
print("写出 naming/data/taste.csv：", len(rows), "字")

# ---------- 6. 二级复核 ----------
rep = []
A = rep.append
A("# 雅度表扩表与二级复核 v1.0\n")
A(f"覆盖 **{len(rows):,}/1,223** 字（100%）。级定义见 `work/p11/build_taste.py` 头注释。\n")

A("## 一、分布\n")
A("| 雅度 | 字数 | 占全库 | 原层 S | 原层 A | 原层 B | 归属层v2 |")
A("|---|---|---|---|---|---|")
for lvl in (5, 4, 3, 2, 1):
    sub = [r for r in rows if r["雅度"] == lvl]
    c = Counter(r["原层"] for r in sub)
    v = Counter(r["层v2"] for r in sub)
    A(f"| {lvl} | {len(sub)} | {len(sub)/len(rows)*100:.1f}% | {c['S']} | {c['A']} | {c['B']} | "
      + "/".join(f"{k}{v[k]}" for k in "SAB" if v[k]) + " |")
A(f"\n层v2（由雅度反推）：S {sum(1 for r in rows if r['层v2']=='S')}／A {sum(1 for r in rows if r['层v2']=='A')}／B {sum(1 for r in rows if r['层v2']=='B')}\n")

A("## 二、与旧 S 池标注的冲突\n")
if conflict:
    A("| 字 | 旧(v1) | 新(v2) | 处理 |")
    A("|---|---|---|---|")
    for ch, a, b in conflict:
        A(f"| {ch} | {a} | {b} | 取 v2 |")
else:
    A("无冲突：v2 对 397 字的判定与 v1 全部一致（v2 是增量标注，未推翻旧结论）。\n")

A("\n## 三、层v2 的迁移（相对 `pool_tiers.csv`）\n")
promote = [r for r in rows if r["原层"] == "B" and r["层v2"] in "SA"] + [r for r in rows if r["原层"] == "A" and r["层v2"] == "S"]
demote = [r for r in rows if r["原层"] == "S" and r["层v2"] == "B"]
A(f"- **升格 {len(promote)} 字**（原机械规则把常用名用字误判为器物/虚词）：")
A("  " + " ".join(f"{r['字']}({r['层v2']})" for r in promote))
A(f"\n- **S→B 降格 {len(demote)} 字**：")
A("  " + (" ".join(f"{r['字']}({r['雅度']})" for r in demote) if demote else "无"))
A("\n- S→A 降格 %d 字，A→S 升格 %d 字" % (
    sum(1 for r in rows if r["原层"] == "S" and r["层v2"] == "A"),
    sum(1 for r in rows if r["原层"] == "A" and r["层v2"] == "S")))

A("\n## 四、一致性检查\n")
# 4.1 部首族跨度过大
RAD = {"木": "木木未末本术朴朵杉杏材村杜杞束条来杨杭杯杰板构析枕林果枝枢架柄柏某染柔柳柴标栈栋栏树校株样核根格桂桃框案梁梅梆梓梗梢梧梨梭梯械梳棉棋棍棒棕棚森椅植椒棠棘棗椒椽椿楚楼榭榜榨榴樊橡檀檐檬",
       "水": "水永汁求汇汉汗江池污水汝汪汰汽沃沈沉沙沫河治沽沾沿泄泉泊法泛泞泠泡波泣泥注泪泰泳泻泽洁洋洒洗洛洞津洪洲活洽派流浅浆济洋浑浓浠浣浮浴海浸涂涅消涌涛涝润涧涨涩淀渊渐渔渗渠渡渣温港湖湘湾湿溃源溜溪溯滋滑滚满滤滨滩滴漂漆漏演漠漫潇潘潜潮潭澄澜澳激濂灌",
       "火": "火灭灯灰灵灶灿灼炉炊炎炒炕炬炭炮炯烁烂烈烘烙烛烟烤烦烧煜照熊熟燃燕燥",
       "金": "金针钉钊钏钓钗钙钝钞钟钠钢钥钦钧钩钮钱钳钻铁铃铅铜铝铭铮银铸铺链销锁锄锅锈锋锐错锡锣锦键锯镇镐镜镶",
       "土": "土地在圾场均址坝坊坎坑坞坟坠坡坤坦坪垒垛垒垣垦垫垮城埂埋域培基堂堆堡堤堪塌塑塔塘塞填境墅墓墙增墟墨壁壤"}
def rad(ch):
    m = re.match(r"[\u2e80-\u9fff]", ch)
    for k, s in RAD.items():
        if ch in s: return k
    return None
bad = []
for k, s in RAD.items():
    chars = [c for c in s if c in {r["字"] for r in rows}]
    if not chars: continue
    lv = [(c, next(r["雅度"] for r in rows if r["字"] == c)) for c in chars]
    hi = [f"{c}{v}" for c, v in lv if v >= 4]
    lo = [f"{c}{v}" for c, v in lv if v <= 2]
    if hi and lo:
        bad.append((k, hi, lo))
A("**同部首族内 4/5 档与 1/2 档并存**（人工抽查项，不必消平，但要看是否合理）：\n")
for k, hi, lo in bad:
    A(f"- {k}部 高：{' '.join(hi)}｜低：{' '.join(lo)}")

A("\n## 五、仍待人工复核\n")
A(f"- 走 rule 兜底（未逐字判定）的 {len(miss)} 字：{' '.join(miss) if miss else '无'}")
A("- 雅度只影响排序权重 0.13，不影响五行合规与硬门槛；争议字改一个数即可，不牵动其他环节。")
A("- 字频口径仍有 184 字为 0（繁简语料失衡的残留），这些字的「稀缺度」偏保守，雅度未受影响。")

open("work/p11/雅度表扩表_v1.0.md", "w", encoding="utf-8").write("\n".join(rep))
print("写出 work/p11/雅度表扩表_v1.0.md")
print("来源分布", dict(src_stat), "｜rule 兜底", len(miss), "｜冲突", len(conflict))
print("层v2：", Counter(r["层v2"] for r in rows))
