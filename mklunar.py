# -*- coding: utf-8 -*-
"""P152：冻结农历月首表（1899-12-01 – 2101-02-28），修 lunar.js 在朔日边界差 1 天。"""
import json
from datetime import date, timedelta
from lunar_python import Solar
rows = []
d = date(1899, 11, 20)
end = date(2101, 3, 1)
while d <= end:
    l = Solar.fromYmd(d.year, d.month, d.day).getLunar()
    if l.getDay() == 1:
        m = l.getMonth()
        tag = ("L%02d" % abs(m)) if m < 0 else ("%03d" % m)
        rows.append("%04d%02d%02d%s%04d" % (d.year, d.month, d.day, tag, l.getYear()))
    d += timedelta(days=1)
out = ("// P152 生成：农历月首表（%d 个月，1899-12 – 2101-02），由 lunar_python 冻结；"
       "生成脚本 work/p152/mklunar.py，勿手改。\n" % len(rows))
out += "(function(g){g.LUNAR_MONTHS=%s;})(typeof window!=='undefined'?window:globalThis);\n" % json.dumps("|".join(rows))
open("/home/user/Doubao/chats/38461192043542018/web/lunar_table.js", "w", encoding="utf-8").write(out)
print("months", len(rows), "bytes", len(out), rows[0], rows[-1])
