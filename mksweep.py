# -*- coding: utf-8 -*-
"""P152：大样本压测集（每个「节」交界 ±2 分钟 + 随机 6000 例，覆盖 1900–2100）。"""
import json, random, sys, os
root = "/home/user/Doubao/chats/38461192043542018"
sys.path.insert(0, root); sys.path.insert(0, os.path.join(root, "bazixiyong"))
from datetime import datetime, timedelta
from bazi_core.paipan import run_paipan, auto_solar_term_day
random.seed(9201)
cases = []
# A) 每个节交界 ±2 分钟（1900–2100）
for y in range(1900, 2101):
    for mo in range(1, 13):
        r = run_paipan(y=y, m=mo, d=15, h=12, minute=0, sex="male")
        if not r.get("ok"): continue
        info = auto_solar_term_day(r["节气参考公历"])
        if not info: continue
        jt = datetime.strptime(info["jie_time"], "%Y-%m-%d %H:%M:%S")
        for off in (-2, 2):
            t = jt + timedelta(minutes=off)
            if t.year < 1900 or t.year > 2100: continue
            cases.append(dict(y=t.year, m=t.month, d=t.day, h=t.hour, mi=t.minute, sex="female"))
# B) 随机 6000 例
for _ in range(6000):
    y = random.randint(1900, 2100); mo = random.randint(1, 12)
    d = random.randint(1, [31,29 if (y%4==0 and y%100!=0) or y%400==0 else 28,31,30,31,30,31,31,30,31,30,31][mo-1])
    cases.append(dict(y=y, m=mo, d=d, h=random.randint(0,23), mi=random.randint(0,59),
                      sex=random.choice(["male","female"])))
out = []
for c in cases:
    try:
        r = run_paipan(y=c["y"], m=c["m"], d=c["d"], h=c["h"], minute=c["mi"], sex=c["sex"])
    except Exception as exc:
        r = {"ok": False, "error": str(exc)}
    if not r.get("ok"):
        out.append(dict(q=c, e={"ok": False, "error": r.get("error")})); continue
    info = auto_solar_term_day(r["节气参考公历"])
    out.append(dict(q=c, e={"ok": True, "bazi": r["八字"], "rizhu": r["日主"], "gongli": r["公历"],
        "jqref": r["节气参考公历"], "nongli": r["农历"], "shengxiao": r["生肖"], "basis": r["时间输入口径"],
        "yuanGongli": r["原始公历"], "calendar": r["历法"], "tsMin": r["真太阳时校正分钟"],
        "dst": r["夏令时回拨"], "sect": r["晚子时流派"], "hourOff": r["hour_stem_day_offset"],
        "warnings": r.get("warnings") or [],
        "jie": None if not info else {"day": info["day"], "name": info["jie_name"], "time": info["jie_time"],
            "exact": info["exact_days"], "curName": info["current_jieqi_name"], "curTime": info["current_jieqi_time"]}}))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref2.json"), "w"), ensure_ascii=False)
print("cases", len(out))
