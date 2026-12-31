# -*- coding: utf-8 -*-
"""命令行：python3 -m naming.cli --surname 李 --birth "2026-12-21 10:00" --sex female --lon 114.06 --top 15"""
from __future__ import annotations
import argparse, json, sys
from .service import run, get_lib


def main(argv=None):
    ap = argparse.ArgumentParser(description="新生儿起名（字义路 MVP）")
    ap.add_argument("--surname", required=True)
    ap.add_argument("--birth", help='公历 "YYYY-MM-DD HH:MM"')
    ap.add_argument("--chart", help='四柱直给 "丙午 庚子 己巳 己巳"')
    ap.add_argument("--sex", default="female", choices=["female", "male"])
    ap.add_argument("--lon", type=float, default=None, help="出生地经度，用于真太阳时")
    ap.add_argument("--no-truesun", action="store_true")
    ap.add_argument("--len", dest="length", type=int, default=2, choices=[1, 2])
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--province", default=None, help="同名估算的省级口径（浙江/福建/广东），不影响打分")
    ap.add_argument("--dup-mode", dest="dup_mode", default="char", choices=["char", "sound"],
                    help="同名怎么算：char 只算同字；sound 同字＋同音（子涵=梓涵）")
    ap.add_argument("--pool", type=int, default=80, help="每五行取字数")
    ap.add_argument("--no-neutral", action="store_true", help="只用有值字，不含无定向")
    ap.add_argument("--mix", action="store_true", help="按五行组合分组展示")
    ap.add_argument("--style", choices=["雅致","大气","清新","温润"], help="字感偏好，只调排序不改合规")
    ap.add_argument("--avoid", default="", help="禁用字（避讳长辈等），逐字排除")
    ap.add_argument("--require", default="", help="必含字，如「玉」")
    ap.add_argument("--gen", default="", help="家族辈分字（1 字），可选")
    ap.add_argument("--sem-quota", type=int, default=3,
                    help="同义类候选配额（默认 3，0＝不限；义类见 naming/data/semclass.csv）")
    ap.add_argument("--rad-quota", type=int, default=4,
                    help="同部首候选配额（默认 10，0＝不限）")
    ap.add_argument("--dup-weight", type=float, default=0.03,
                    help="爆款降权：同名越多扣越多（默认 0.03，0＝关）")
    ap.add_argument("--gen-pos", type=int, default=0, choices=[0, 1, 2],
                    help="辈分字位置：0 任意 / 1 第一字 / 2 第二字")
    ap.add_argument("--report", help='为指定单名出报告，如 "松婉"')
    ap.add_argument("--report-top", type=int, default=0, help="为前 N 个候选生成报告")
    ap.add_argument("--out", help="报告输出路径（.md）")
    ap.add_argument("--tiers", choices=["s","sa","all"], default="sa",
                    help="名池层级：s 精挑（默认）/ sa 加次选 / all 全部可用")
    ap.add_argument("--stroke", choices=["kx","cn"], default="kx",
                    help="字形路笔画口径：kx 康熙（默认） / cn 现代简体")
    ap.add_argument("--no-shape", action="store_true", help="关闭字形路（五格三才）维度")
    ap.add_argument("--band", choices=["off", "prefer", "only"], default="off",
                    help="笔画带（NameEvaluation 前半段）：off 不干预／prefer 带内优先／only 只看带内")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    p, cands = run(a.surname, birth=a.birth, sex=a.sex, lon=a.lon,
                   truesun=not a.no_truesun, length=a.length, top=a.top,
                   chart=a.chart, pool_size=a.pool, allow_neutral=not a.no_neutral,
                   style=a.style, avoid=a.avoid, require=a.require,
                   gen=a.gen, gen_pos=a.gen_pos,
                   dup_w=a.dup_weight, dup_mode=a.dup_mode, dup_prov=a.province,
                   rad_q=a.rad_quota, sem_q=a.sem_quota,
                   stroke_mode=a.stroke, use_shape=not a.no_shape, pool_mode=a.tiers,
                   band=a.band)
    if getattr(p, "band", None):
        print("【笔画带】推荐 x=" + "、".join(str(v) for v in p.band["x"])
              + f"（前 3：{'、'.join(str(v) for v in p.band['top3'])}，模式 {p.band['mode']}；"
              + f"候选 {len(cands)} 个里带内 {p.band.get('hitPicked')} 个）")
    if a.report or a.report_top:
        from .report import render_batch, render_name
        from .scoring import score
        lib = get_lib()
        if a.report:
            chars = [lib.get(ch) for ch in a.report]
            miss = [a.report[i] for i, c in enumerate(chars) if c is None]
            if miss:
                print("字库无此字：", "、".join(miss), file=sys.stderr); return 2
            sc = score(a.report, chars, p, a.surname, 0.0, lib, style=a.style,
                       stroke_mode=a.stroke, use_shape=not a.no_shape, pool_mode=a.tiers)
            if sc is None:
                print("该名被硬门槛拦下（溶于忌用或谐音负面），请换名", file=sys.stderr); return 2
            md = render_batch(a.surname + a.report, [sc], p, lib, a.style,
                              extra_note=f"指定单名评估：{a.report}")
        else:
            md = render_batch(a.surname, cands[:a.report_top], p, lib, a.style,
                              extra_note=f"候选前 {a.report_top} 名")
        if a.out:
            open(a.out, "w", encoding="utf-8").write(md)
            print("报告已写入", a.out)
        else:
            print(md)
        return 0
    from .duplication import estimate as _dup
    if a.json:
        print(json.dumps({"profile": p.to_dict(), "notes": p.notes,
                          "summary": p.summary_line(),
                          "candidates": [{"name": c.name, "given": c.given, "score": c.score,
                                          "dup": {k: round(v, 4) if isinstance(v, float) else v
                                                  for k, v in _dup(c.name, a.surname).items()
                                                  if k in ("per_year", "lo", "hi", "level",
                                                           "prov_mult", "per_year_char",
                                                           "per_year_sound", "sound_ratio")},
                                          **c.detail} for c in cands]},
                         ensure_ascii=False, indent=2))
        return 0
    print("【八字】", p.summary_line())
    print("【权重】", " ".join(f"{w}:{p.weight_of(w):+.2f}" for w in ("木","火","土","金","水")))
    for n in p.notes:
        print("  ·", n)
    if a.mix:
        from .generator import generate_grouped
        g = generate_grouped(p, get_lib(), surname=a.surname, length=a.length,
                             per_group=4, pool_size=a.pool, allow_neutral=not a.no_neutral)
        for k, v in g.items():
            print(f"\n【组合 {k}】")
            for c in v:
                print(f"   {c.name}  {c.score:.3f}  [{c.detail['why']}]  {''.join(c.detail['phonetic_notes'])}")
        return 0
    from .duplication import estimate as _dup, fmt as _fd, prov_note
    if a.province:
        print(f"同名口径：{prov_note(a.province)}")
    print(f"\n【候选 {len(cands)}】")
    for i, c in enumerate(cands, 1):
        d = _dup(c.name, a.surname, province=a.province, mode=a.dup_mode)
        tag = "同音≈" if a.dup_mode == "sound" else "同名≈"
        print(f"{i:>2}. {c.name}  {c.score:.3f}  {tag}{_fd(d['per_year'])}/年({d['level']})  "
              + "、".join(f"{x['ch']}{x['wx']}" for x in c.detail["chars"])
              + f"  [{c.detail['why']}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
