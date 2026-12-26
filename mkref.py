# -*- coding: utf-8 -*-
"""P152：为 JS 排盘层生成对账样本（Python 侧唯一真值）。"""
import json, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, "/home/user/Doubao/chats/38461192043542018/bazixiyong")
from datetime import datetime, timedelta
from bazi_core.paipan import run_paipan, auto_solar_term_day, paipan_meta

random.seed(1520)
cases = []
def add(y,m,d,h,mi,**kw):
    c = dict(y=y,m=m,d=d,h=h,mi=mi,sex=kw.pop("sex","female"))
    c.update(kw); cases.append(c)

# 1) 节气交界 ±61 分钟（含跨年）
tested = 0
for y in range(1960, 2030, 3):
    for mo in range(1, 13):
        for dd in (5, 6, 7, 8, 20, 21, 22, 23):
            try: r = run_paipan(y=y, m=mo, d=dd, h=12, minute=0, sex="female")
            except Exception: continue
            if not r.get("ok"): continue
            info = auto_solar_term_day(r.get("节气参考公历"))
            if not info or info["exact_days"] > 1.0: continue
            jt = datetime.strptime(info["jie_time"], "%Y-%m-%d %H:%M:%S")
            for off in (-61, -7, 7, 61):
                t = jt + timedelta(minutes=off)
                add(t.year, t.month, t.day, t.hour, t.minute); tested += 1
            if tested > 600: break
        if tested > 600: break
    if tested > 600: break

# 2) 随机 600 例
for _ in range(600):
    y = random.randint(1950, 2030); mo = random.randint(1, 12); d = random.randint(1, 28)
    add(y, mo, d, random.randint(0, 23), random.randint(0, 59), sex=random.choice(["male","female"]))

# 3) 晚子时/早子时/午夜/闰日
for y in (1988, 2000, 2024):
    for (mo, d) in ((1, 1), (2, 29), (6, 30), (12, 31)):
        for h in (0, 23):
            for mi in (0, 30, 59):
                add(y, mo, d, h, mi)
# 4) 夏令时边界 1986-1991
for (s, e) in [("1986-05-04","1986-09-14"),("1987-04-12","1987-09-13"),("1988-04-10","1988-09-11"),
               ("1989-04-16","1989-09-17"),("1990-04-15","1990-09-16"),("1991-04-14","1991-09-15")]:
    for ds in (s, e):
        dt = datetime.strptime(ds, "%Y-%m-%d")
        for h, mi in ((1, 30), (2, 0), (2, 30), (3, 0), (12, 0)):
            add(dt.year, dt.month, dt.day, h, mi, time_basis="china_civil")
# 5) 真太阳时（东/西经度）
for lon in (75.99, 87.62, 104.07, 121.42, 126.63):
    for (y,mo,d,h,mi) in ((2024,3,15,6,0),(2024,9,1,18,30),(1988,6,1,12,0),(1995,1,20,0,30)):
        add(y,mo,d,h,mi,truesun=True,lon=lon)

out = []
fail = 0
for c in cases:
    try:
        r = run_paipan(birth=None, y=c["y"], m=c["m"], d=c["d"], h=c["h"], minute=c["mi"],
                       sex=c["sex"], lon=c.get("lon"), truesun=c.get("truesun", False),
                       time_basis=c.get("time_basis"))
    except Exception as exc:
        r = {"ok": False, "error": str(exc)}
    if not r.get("ok"):
        out.append(dict(q=c, e={"ok": False, "error": r.get("error")}))
        fail += 1
        continue
    info = auto_solar_term_day(r.get("节气参考公历"))
    meta = paipan_meta(r)
    out.append(dict(q=c, e={
        "ok": True,
        "bazi": r["八字"], "rizhu": r["日主"],
        "gongli": r["公历"], "jqref": r["节气参考公历"], "nongli": r["农历"], "shengxiao": r["生肖"],
        "basis": r["时间输入口径"], "yuanGongli": r["原始公历"], "calendar": r["历法"],
        "tsMin": r["真太阳时校正分钟"], "dst": r["夏令时回拨"], "sect": r["晚子时流派"],
        "hourOff": r["hour_stem_day_offset"], "warnings": r.get("warnings") or [],
        "jie": None if not info else {"day": info["day"], "name": info["jie_name"], "time": info["jie_time"],
                                      "exact": info["exact_days"], "curName": info["current_jieqi_name"],
                                      "curTime": info["current_jieqi_time"]},
    }))

base = os.path.dirname(os.path.abspath(__file__))
json.dump(out, open(os.path.join(base, "ref.json"), "w"), ensure_ascii=False)
print("cases", len(out), "paipan_fail", fail, "size", os.path.getsize(os.path.join(base,"ref.json")))
