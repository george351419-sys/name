# -*- coding: utf-8 -*-
"""P152：把 lunar_python 的 24 节气时刻冻结成 JS 表（1900–2100），消除浮点秒差。"""
import json
from lunar_python import Solar
NAMES = ["冬至","小寒","大寒","立春","雨水","惊蛰","春分","清明","谷雨","立夏","小满","芒种",
         "夏至","小暑","大暑","立秋","处暑","白露","秋分","寒露","霜降","立冬","小雪","大雪"]
idx = {n:i for i,n in enumerate(NAMES)}
rows = {}
for y in range(1899, 2102):
    t = Solar.fromYmd(y, 6, 1).getLunar().getJieQiTable()
    for k, s in t.items():
        if k in idx:
            rows[(s.toYmdHms(), k)] = True
items = sorted(rows.keys())
def key(x): return (x[0], idx[x[1]])
items.sort(key=key)
packed = ",".join(s.replace("-","").replace(" ","").replace(":","") + "%02d" % idx[n] for s,n in items)
out = ("// P152 生成：lunar_python 冻结的 24 节气时刻（北京时间，1900–2100），"
       "共 %d 条；生成脚本 work/p152/mkjieqi.py，勿手改。\n" % len(items))
out += "(function(g){g.JIEQI_NAMES=%s;\ng.JIEQI_TABLE=%s;\n})(typeof window!=='undefined'?window:globalThis);\n" % (
    json.dumps(NAMES, ensure_ascii=False), json.dumps(packed))
open("/home/user/Doubao/chats/38461192043542018/web/jieqi_table.js","w",encoding="utf-8").write(out)
print("entries", len(items), "bytes", len(out), "first", items[0], "last", items[-1])
