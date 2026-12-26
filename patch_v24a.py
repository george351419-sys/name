# -*- coding: utf-8 -*-
import io, re
p = '/home/user/Doubao/chats/38461192043542018/prd_newborn_naming_v1.md'
s = io.open(p, encoding='utf-8').read()
pairs = []

# ---------- P1-5 一画字不作名用字 ----------
pairs.append(('| a | 名首字的笔画（按所选口径） |',
 '| a | 名首字的笔画（按所选口径）；下限 2 画，一画字（一、乙）不作名用字，见下方“单名下界” |'))

pairs.append(('笔画按用户所选口径取数：选简体时用现行规范笔画，不做部首折算；',
 '''**单名笔画下界（V2.4 明确，评审 P1-5）**：名用字笔画 **a ≥ 2**，单名亦有 a = X ≥ 2。一画字只有“一”“乙”两个字，作名用字既无字义空间也几乎必被误读，故不作候选；输入侧（入口 B 点名测评）与字库侧双重校验，命中即提示“名用字至少 2 画”，不进入扫描与参考分布。因此 8.5 的扫描区间 [2, 24] 与 8.6 的枚举范围 [2, X_ref_max] 对单名、双名都成立，不再有“合法的 a = 1 却被静默排除”的缝隙。

笔画按用户所选口径取数：选简体时用现行规范笔画，不做部首折算；'''))

# ---------- 8.6 分布枚举口径对齐 ----------
pairs.append(('- 枚举范围：双名 a ≥ 1、b ≥ 1、a + b ∈ [2, X_max]，约 276 组；单名 a ∈ [2, X_max]，约 23 组。',
 '- 枚举范围：双名 a ≥ 2、b ≥ 1、a + b ∈ [2, X_REF_MAX]，约 276 组；单名 a ∈ [2, X_REF_MAX]，23 组。两处的下界都是 2（8.1 的单名下界），与扫描区间一致。'))

# ---------- P0-3 理论 X 依赖参数 ----------
pairs.append(('- **理论 X**：只依赖 s、z 与笔画口径，8 个点穷举全部合法 X，得到理论最优组。',
 '''- **理论 X**：依赖 (s, f, m, z, sex, 姓氏模式, 名型, 笔画口径) 这 8 个参数，穷举全部合法 X 得到理论最优组。**不是只依赖 s、z**——详见下方“理论 X 到底依赖什么”。'''))

pairs.append(('排序与报告用**可实现 X**，取前三为 X1、X2、X3；理论 X 同时展示，用来回答“为什么某个笔画总数没出名字”。',
 '''排序与报告用**可实现 X**，取前三为 X1、X2、X3；理论 X 同时展示，用来回答“为什么某个笔画总数没出名字”。

**理论 X 到底依赖什么（V2.4 修正，评审 P0-3）**：上一版写“只依赖 s、z 与笔画口径”，这是错的。参与扫 X 的 8 个评价点里，有三个含父母姓氏笔画：

- 财帛宫 = f + m + a + b
- 事业宫 = f + m + a + b + z
- 配偶宫 = m + z

f、m 是常数项，但吉凶不是线性函数：地支按 mod 12、九星按 mod 8、天干按 mod 10 取相位。给所有 X 同时加上 (f + m)，等于整体平移相位——两个 X 的相对高低完全可能翻转。事业宫、配偶宫的权重还随 sex 变化（2.0/1.5 与 1.5/2.0），权重一变，加权和的最优解也会变。所以“它们是常数所以不影响排序”这个直觉不成立。

结论与要求：

1. **理论 X 的缓存键必须包含 (stroke_mode, s, f, m, z, sex, surname_mode, 名型)**，只用 s、z 做键会把不同 f、m 的结果混在一起。
2. 简化模式停用了三个宫位，其理论 X 退化为只依赖 (stroke_mode, s, z, sex, 名型)——这不是特例，是同一公式在 5 点集合下的自然结果。
3. 实现方不得对该依赖做优化假设；**XS 类金标必须有“同 s、z，不同 f、m”与“同 f、m，不同 sex”两组对照**，记录理论 X 排序是否变化（14.7）。若某次实测确实不变化，也只能记录为“该样本未变化”，不能升级为全局假设。'''))

# ---------- P0-2 6.2 阶段 8—10 ----------
pairs.append(('| 8 | X 层（前置计算） | s、z、口径 | 9 个评价点中除地格外的 8 点扫 X，得到理论 X 与可实现 X | X1、X2、X3 |\n| 9 | 拆分层（前置计算） | X1—X3、s、z | 每 X 枚举 a = 1…X−1，算 9 个评价点 S2 与分卦 S3，R = 0.75·S2 + 0.25·S3，每 X 留前 3 | 每 X 的最佳拆分 |\n| 10 | 名字级打分 | 候选名 + 第 7—9 步结论 | 七维打分（含生肖扣分、笔画/梅花按固定参考分布归一） | 子分、三层分、总分 |',
 '''| 8 | 理论 X（前置计算，可缓存） | s、f、m、z、sex、笔画口径、姓氏模式、名型 | 按象限取点（完整 8 点／简化 5 点，均不含地格），穷举 2—24 并排序 | 理论 X1—X3（**只用于解释，不出名字**） |
| 9 | 可实现 X 与拆分层（前置计算，须在字池之后） | 第 8 步结果 + 五行准入集合、性别倾向、生僻／避讳／负面义、用户改选；X1—X3、s、f、m、z、sex、month_branch | 先滤出字池真能凑出的 X；再逐 X 枚举拆分——**双名** a=1…X−1、b=X−a≥1，算 S2 + S3_split + S3_total；**单名** a=X、b=0，只算 S2 + S3_total | 可实现 X1—X3 与补位标记；双名每 X 3 个推荐拆分（含三个原始分与归一值），单名只有 S2、S3_total |
| 10 | 名字级打分 | 候选名 + 第 7、9 步结论 | 七维打分：笔画取所属拆分的 norm(S2) 后减生肖扣分；梅花双名 0.75/0.25 合成、单名只取总卦；语言分按名型走 8.8.4 双名表或单名表 | 子分、三层分、总分 |'''))

pairs.append(('2. **第 8—9 步与具体字无关**。X 层只依赖 s、z 与口径，拆分层只依赖 X、s、z，可在用户填完姓氏与生日后预计算并缓存。',
 '''2. **第 8 步与第 9 步必须拆成两段缓存**（V2.4，评审结构问题 1）：

   - **理论 X（第 8 步）**：只依赖命盘与姓名参数（s、f、m、z、sex、姓氏模式、名型、口径），拿到生日与父母姓就能算，可缓存。**注意它也依赖 f、m、sex，缓存键不能只用 s、z**（8.5）。
   - **可实现 X（第 9 步）**：依赖五行准入、性别倾向、生僻等级、避讳、负面字义、用户自定义五行——这些要等用户做完五行确认页才确定，**不能提前算，也不能与字库无关地缓存**。

   上一版把两者都描述为“与具体字无关、填完姓氏生日即可预计算”，会把“字池相关”的计算误标成“与字库无关”，导致缓存命中脏数据。'''))

# ---------- P0-1 重写 8.10 ----------
new_810 = '''### 8.10 伪代码

V2.4 整段重写（评审 P0-1）：上一版单名分支存在三段残留——同一拆分被算两次（`keep_top3_per_X` 连调两次）、第二次回退到旧函数 `meihua()` 与未定义的 `refS3`、参考分布初始化没有 `month_branch` 也没有 split/total 之分。这里不再打补丁。

```
输入: s, f, m, z, sex, mode, surname_source, top[1..3], avoid[], dict,
      stroke_mode, month_branch, 名型(双名|单名), 姓氏模式(完整|简化)

# ---- 0. 两个上限，永不合并 ----
X_scan_max = 24 或 该口径下最大合法X   # 扫描用，随笔画口径变化（8.5）
X_REF_MAX  = 24                       # 参考分布固定上限，规则参数，与字库无关（D-46）

# ---- 1. 四套参考分布；S3 两轨都含 month_branch ----
POINTS       = points_of(姓氏模式, 名型)      # 9 / 8 / 6 / 5，见 8.3 四象限
ref_S2       = build_ref_S2(stroke_mode, s, f, m, z, sex, surname_source,
                            姓氏模式, 名型, RULE_VERSION, X_REF_MAX)
ref_S3_split = build_ref_S3_split(stroke_mode, month_branch, z, 名型, RULE_VERSION, X_REF_MAX)
ref_S3_total = build_ref_S3_total(stroke_mode, s, month_branch, 名型, RULE_VERSION, X_REF_MAX)
ref_id       = hash(ref_S2) + ":" + hash(ref_S3_split) + ":" + hash(ref_S3_total)

# ---- 2. 理论 X：8 个参数，不是 2 个 ----
theory_X = sort_by_points([X for X in 2..X_scan_max if has_valid_split(X, 名型)],
                          key=(s, f, m, z, sex, 姓氏模式, 名型, stroke_mode, POINTS))

# ---- 3. 可实现 X：必须在字池过滤之后 ----
real_X = achievable_X(dict, top, mode, avoid, sex, 名型)
X123   = top3(real_X)
for X in theory_X:                       # 补位只展示，永不进候选
    if len(X123) < 3 and X not in X123:
        X123.append(X | theoretical_only = true)

# ---- 4. 拆分枚举：双名 / 单名两条互斥路径 ----
splits = []
for X in X123 where not theoretical_only:
    if 名型 == 双名:
        for a in 1..X-1:
            b   = X - a                  # b ≥ 1 由循环边界保证
            S2  = Σ score_point(p, a, b, s, f, m, z, sex) for p in POINTS
            S3s = meihua_split(a, b, z, month_branch)          # 分卦
            S3t = meihua_total(a, b, s, z, month_branch)       # 总卦
            n2, n3s, n3t = norm(S2, ref_S2), norm(S3s, ref_S3_split), norm(S3t, ref_S3_total)
            R = 0.75*n2 + 0.25*n3s
            splits.append(Split(X, a, b, S2, S3s, S3t, n2, n3s, n3t, R, ref_id))
    else:                                # 单名：b 恒为 0，a 就是 X，只算一次
        a, b = X, 0
        S2  = Σ score_point(p, a, b, s, f, m, z, sex) for p in POINTS     # 8 或 5 点
        S3t = meihua_total(a, b, s, z, month_branch)                      # 只有总卦
        n2, n3t = norm(S2, ref_S2), norm(S3t, ref_S3_total)
        R = 0.75*n2 + 0.25*n3t
        splits.append(Split(X, a, 0, S2, None, S3t, n2, None, n3t, R, ref_id))

recommended = keep_top3_per_X(splits)    # 推荐拆分，只影响生成优先级，不否决其它拆分

# ---- 5. 名字级打分：读 Split 对象，不读循环临时变量 ----
for name in candidates:                  # 只来自可实现 X
    sp      = match_split(name.X, name.a, name.b)     # 无匹配则记为"偏离"
    s_bazi  = match_score(top, name.elements, mode)              # 8.2 模式分档
    s_bihua = clamp(sp.n2 - zodiac_penalty(name, z), 0, 100)     # penalty ≥ 0（8.8.3）
    s_mei   = (0.75*sp.n3s + 0.25*sp.n3t) if 名型 == 双名 else sp.n3t   # 单名只取总卦
    s_lang  = language_scores(name, surname, province, 名型)      # 双名表 / 单名表
    total   = weighted_sum(profile)                              # D-11
    layers  = three_layer_scores(name)                           # 8.8.5

rerank_with_diversity(candidates)

# 拒绝分支（7.3）：严格无解 → 宽松；单名宽松是 no_op，直接提示调整条件；
# 不自动进自定义模式；单名不得出现"已为你放宽"文案。
```

五条实现约束（对应上一版的四个坑）：

| 约束 | 说明 |
|---|---|
| 一个拆分只算一次 | 单名分支只出现一次 `norm` + 求和，不存在第二次 `keep_top3_per_X` |
| 禁止旧函数 | `meihua()` 已废弃，只有 `meihua_split()` 与 `meihua_total()`；代码里出现 `meihua(` 即为回归 |
| 分布必须三套齐 | `ref_S2`、`ref_S3_split`、`ref_S3_total` 三个都要建，S3 两轨都要传 `month_branch`；不存在 `refS3` 这个中间变量 |
| 上限分开命名 | `X_scan_max` 与 `X_REF_MAX` 是两个常量，参考分布只用后者 |
| 候选自带数据 | `Split` 对象存 S2、S3_split、S3_total、三个归一值、R、`ref_id`；打分阶段从对象读，不依赖循环变量，避免"最后一个 X 的值"污染全部名字 |

'''
start = s.index('### 8.10 伪代码')
end = s.index('### 8.11 口径冲突与建议')
s = s[:start] + new_810 + s[end:]

for o, n in pairs:
    assert s.count(o) == 1, (s.count(o), o[:60])
    s = s.replace(o, n)

io.open(p, 'w', encoding='utf-8').write(s)
print('A ok', len(s))
