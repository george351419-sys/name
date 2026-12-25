# 数字户口本（P90）

每个数都要能回答两件事：**它是多少**、**它凭什么**。这张表是前一件——同一个数在多个页面出现时，
必须等于引擎现算值；表里抓到的每一处都在下面。

| 指标 | 现算 | 出现处 | 结论 |
|---|---|---|---|
| `pool` 名池字数 | 1223 | app.js、caliber.html、changelog.html、index.html、report.js（9 处） | ✓ |
| `S` S 精挑层 | 374 | index.html（1 处） | ✓ |
| `sa` S＋A 合计 | 804 | changelog.html、index.html（4 处） | ✓ |
| `sem` 义类数 | 238 | caliber.html、changelog.html、index.html（6 处） | ✓ |
| `genEx` 辈分备用表 | 23 | changelog.html、index.html（2 处） | ✓ |
| `dialRows` 方言表行数 | 3603 | changelog.html、index.html（4 处） | ✓ |
| `yinRows` 音韵/方言表行数 | 3603 | changelog.html、index.html（6 处） | ✓ |
| `dualN` 双值声母全查数 | 88 | caliber.html、changelog.html、index.html（5 处） | ✓ |
| `cant` 粤语覆盖字数 | 1223 | changelog.html、index.html（2 处） | ✓ |
| `qHi` q 上界 | 0.11 | caliber.html、changelog.html、data.js、index.html（4 处） | ✓ |
| `qLo` q 下界 | 0.03 | app.js、caliber.html、changelog.html、data.js、index.html（5 处） | ✓ |
| `dialDefault` 方言默认权重 | 0.05 | app.js、index.html（2 处） | ✓ |
| `dialMax` 方言权重上界 | 0.20 | app.js、caliber.html、changelog.html、data.js、index.html（5 处） | ✓ |
| `dialCand` 方言实测候选数 | 753 | data.js（1 处） | ✓ |
| `dialHit` 方言实测撞音数 | 0 | data.js（1 处） | ✓ |
| `dialDrop05` 方言 0.05 档下沉 | 0 | data.js（1 处） | ✓ |
| `dialDrop20` 方言 0.20 档下沉 | 0 | data.js（1 处） | ✓ |
| `surCantRows` 姓氏雷区表行数 | 7 | data.js（1 处） | ✓ |

生成器：`work/p90/consistency.py --write`；自检：`--check`（有差异非 0 退出）。
