# -*- coding: utf-8 -*-
import io
p = '/home/user/Doubao/chats/38461192043542018/prd_newborn_naming_v1.md'
s = io.open(p, encoding='utf-8').read()
pairs = []

# ---------- 8.12 众数平局与交集排序 ----------
pairs.append((
 '| **喜用交集为空** | 不静默取任一盘：列出各时辰的 Top1，按出现频次取众数作为“候选喜用”，confidence 置 0.3 并强制提示“需补出生时间”；用户可手动指定 |',
 """| **喜用交集为空** | 不静默取任一盘：列出各时辰的 Top1，按出现频次取众数作为“候选喜用”，confidence 置 0.3 并强制提示“需补出生时间”；用户可手动指定 |
| **众数平局**（V2.3） | 不允许任选其一。列出并列五行（最多 3 个）作为“候选喜用组”，confidence 降到 0.2，页面直接要求用户手动指定或补充出生时间；未指定前不生成候选 |
| **交集非空时的排序** | 先按该五行在 12 盘中作为 Top1 的出现次数降序；次数相同按 bazixiyong 的 role 优先级（主用 > 喜神 > 调候）；仍相同按五行相生序（木火土金水）。取前三为 Top1—Top3，并记录排序依据 |"""))

# ---------- 8.12.1 术语与海外时区 ----------
pairs.append((
 '| 1 | 取用户输入的当地民用时间（LMT 意义上的钟表时间） | 若用户只给日期，进入 12 时辰枚举 |',
 '| 1 | 取出生地在该日期的**当地法定民用时间 Local Civil Time**（用户看到的钟表时间，不是地方平时 LMT） | 若用户只给日期，进入 12 时辰枚举 |'))
pairs.append((
 '| 2 | 夏令时扣除 | 中国 1986—1991 年夏令时段先减 1 小时；表随 dict_version 冻结 |',
 '| 2 | 夏令时扣除 | 中国 1986—1991 年夏令时段先减 1 小时；海外出生地按 IANA tzdata 的历史规则处理，tzdata 版本随 dict_version 冻结，报告注明所用版本 |'))

# ---------- 14.3 按参数元组验证 ----------
pairs.append((
 """1. **归一化稳定**：同 (口径, s, z, 性别) 下，不论候选池如何过滤，同一拆分的 norm 值恒定。
2. **跨版本可回溯**：旧报告能用当时 dict_version + rule_version 复算出同样分数。""",
 """1. **归一化稳定（按参数元组分别验证，V2.3）**：
   - S2：同一 R_S2 参数元组（口径、s、f、m、z、性别、姓名来源、名型、姓氏模式、rule_version）下，候选池如何过滤都不改变 norm 值；
   - S3：同一 R_S3_split／R_S3_total 参数元组（含 month_branch）下，同样恒定；
   - 换月令、换 f/m、换名型，norm 值允许且必须变化——不变说明参数没生效。
2. **ID 一致**：报告里的 normalization_reference_id 必须能由参数元组重算出来，逐段相等。
3. **跨版本可回溯**：旧报告能用当时 rule_version 复算出同样分数；字库升级（dictionary_version 变化）后旧报告的百分位必须不变——参考分布只依赖规则参数与固定枚举上限 X_ref_max=24，不依赖字库。
4. **分布不为空**：四象限（完整/简化 × 双名/单名）各有对应分布，缺一套即判失败。"""))

# ---------- 9.1 字段补齐 ----------
pairs.append((
 '| wuxing_primary | string | 主口径五行（字义 50% + 字形 30% + 音韵 20%，见 8.2.1） |\n| wuxing_confidence | string | high／mid／low：三路一致／两路一致／三路分歧 |',
 """| wuxing_semantic / wuxing_glyph / wuxing_phonetic | string\\|null | 三路各自结论，null 表示该路作废 |
| wuxing_primary | string | 主五行，按 R-WX-01 多数决规则得出（8.2.1），**不是加权求和** |
| wuxing_source_count | int | 有效路数 3／2／1 |
| wuxing_confidence | string | high／mid／low／single：三路一致／两路一致／三路分歧／单源判定 |
| wuxing_rule_version | string | 判定规则版本，用于回溯 |"""))

pairs.append((
 '| meaning | string | 字义 |\n| imagery | array | 意象标签 |',
 """| meaning | string | 字义文本 |
| semantic_polarity | enum | positive／neutral／negative，语言评分 S_字义 的输入（8.8.4） |
| imagery | array[object] | 每个元素 `{cluster, weight}`，cluster 取自 60 个意象簇，weight 0—1 |
| structure_type | enum | left_right／top_bottom／single／enclosed／semi_enclosed，字形结构分五类（8.8.4） |"""))

pairs.append((
 '| pinyin | array | 多音字存多条 |\n| tone | array | 对应声调 |',
 '| pinyin | array | 多音字存多条；每条附 `rank`（常用度序号）与 `sense`（该读音对应义项） |\n| tone | array | 对应声调 |\n| pinyin_default | int | 默认采用读音在 pinyin 数组中的下标；两读均常用且 sense 不同时置 null 并进否决 |'))

pairs.append((
 '| poem_refs | array | 出处（篇名、作者、原句） |',
 """| poem_refs | array[object] | `{title, author, line, match_status, semantic_review}`；match_status = exact／fuzzy／none，semantic_review = passed／rejected／pending |
| lang_label_version | string | 语言标签（极性、意象簇、结构、读音）的标注版本 |
| lang_review_status | enum | draft／reviewed／dual_checked，语言标签人工复核状态 |"""))

# ---------- 2.2 / 14.2 专家分工 ----------
pairs.append((
 '| 生成质量 | 专家盲评均分 ≥ 4.0/5 | 5 位评审，五维量表（音律、字义、字形、文化出处、整体协调），命理另设顾问评 |',
 '| 生成质量 | 语言五维均分 ≥ 4.0，且 ICC(2,3) ≥ 0.70 | **3 位语言专家**评五维（音律、字义、字形、文化出处、整体协调）；命理另由 3 位命理顾问评 |'))

pairs.append((
 """5 位评审（3 位命理顾问、2 位语文老师）盲评 100 个名字，统一五维李克特量表：音律、字义、字形、文化出处、整体协调。

命理维度（喜用、笔画、卦象）由 3 位命理顾问单独一轮打分，不让语文老师评命理，也不让命理顾问给“好不好听”下结论。""",
 """分两组，各 3 人，互不交叉（V2.3 修正原文“5 位评审”与分工的矛盾）：

| 组 | 人数 | 评什么 | ICC 口径 |
|---|---|---|---|
| 语言组 | 3 位语言／语文专家 | 五维李克特量表：音律、字义、字形、文化出处、整体协调 | ICC(2,3)，同一批 100 个名字 |
| 命理组 | 3 位命理顾问 | 喜用匹配、笔画数理、卦象，单项 1—5 | ICC(2,3)，同一批 100 个名字 |

不许语言组评命理、也不许命理组评“好不好听”。两组的均分与 ICC 各自独立计算，不合并成一个“5 人总评”。"""))

for o, n in pairs:
    if s.count(o) != 1:
        raise SystemExit('MISS %d :: %s' % (s.count(o), o[:70]))
    s = s.replace(o, n)
io.open(p, 'w', encoding='utf-8').write(s)
print('J ok', len(s))
