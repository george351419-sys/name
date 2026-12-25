# -*- coding: utf-8 -*-
"""P110 扫码体检：把印出来的那张纸（PDF）真的渲染成图，再用解码库把它读回来。

为什么非要有这一步：P109 我验的是 QR.encode（传了 mask:0），而纸上走的是 QR.svg（没传 mask）。
两条路，验的不是同一条——纸上那个码**根本解不出来**。所以这里的证据必须是：
「PDF → 图 → 解码 → 与期望字符串逐字相等」，不是「矩阵与金标一致」。

两个分辨率都跑，因为它们是两件不同的事：
  300dpi ≈ 手机凑近拍（每格约 4px）；
  150dpi ≈ 低档扫描/传真（每格约 2px）。

**主判用 zxing-cpp，不是 cv2。** 理由不是偏好：cv2 自带的 QRCodeDetector 在 v19 上连
python-qrcode 的金标都读不出来（金标与我们的矩阵 0 差、cv2 全 fail、zxing 2px/格就过）。
拿一个在高版本上失效的解码器判「能不能扫」，只会把好码判成坏码。
cv2 的结果仍记录下来，用来提醒这件事本身。
"""
import json
import pathlib
import subprocess
import sys

import cv2
import numpy as np
import zxingcpp

ROOT = pathlib.Path(__file__).resolve().parents[2]
CASES = ROOT / "work/p110/cases.json"
TMP = pathlib.Path("/tmp/p110scan")


def pages(pdf: pathlib.Path, dpi: int):
    TMP.mkdir(parents=True, exist_ok=True)
    for old in TMP.glob("*"):
        old.unlink()
    subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-f", "1", "-l", "1", str(pdf), str(TMP / "p")], check=True)
    return sorted(TMP.glob("p*.png"))


def decode_zxing(png: pathlib.Path):
    img = cv2.imread(str(png))
    if img is None:
        return ""
    try:
        r = zxingcpp.read_barcodes(img)
    except Exception:
        return ""
    if r:
        return r[0].text
    h, w = img.shape[:2]
    # 300dpi 的 A5 整页约 1748×2480，解码库偶尔对这么大的图「看不见」码（P119 实测过一次
    # 李_male_n2 读 0 字符、同一张图 150dpi 立刻读出）。按长边缩两档再试——
    # 这不是放宽判据：读出来的字符串仍要与期望**逐字相等**才算过。
    for sc in (0.72, 0.5):
        try:
            small = cv2.resize(img, (int(w * sc), int(h * sc)), interpolation=cv2.INTER_AREA)
            r = zxingcpp.read_barcodes(small)
        except Exception:
            r = []
        if r:
            return r[0].text
    for y0, x0 in [(int(h * .55), 0), (int(h * .5), 0), (int(h * .6), 0), (0, 0)]:
        sub = img[y0:h, x0:min(w, int(w * .55))]
        try:
            r = zxingcpp.read_barcodes(sub)
        except Exception:
            r = []
        if r:
            return r[0].text
    return ""


def decode_cv2(png: pathlib.Path):
    img = cv2.imread(str(png))
    if img is None:
        return ""
    det = cv2.QRCodeDetector()
    txt, _, _ = det.detectAndDecode(img)
    if txt:
        return txt
    # 解码库偶尔对整页大图不敏感：缩到二维码附近再试一次（只裁左下角到 40% 宽）
    h, w = img.shape[:2]
    for box in [(0, int(h * 0.55), int(w * 0.45), h), (0, int(h * 0.5), int(w * 0.5), h)]:
        x0, y0, x1, y1 = box
        sub = img[y0:y1, x0:x1]
        txt, _, _ = det.detectAndDecode(sub)
        if txt:
            return txt
    return ""


def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    rows, fail = [], []
    for c in cases:
        pdf = ROOT / c["pdf"]
        got300 = decode_zxing(pages(pdf, 300)[0]) if pages(pdf, 300) else ""
        got150 = decode_zxing(pages(pdf, 150)[0]) if pages(pdf, 150) else ""
        cv300 = decode_cv2(pages(pdf, 300)[0]) if pages(pdf, 300) else ""
        ok300 = got300 == c["expect"]
        rows.append({"tag": c["tag"], "mode": c["mode"], "v": c["qv"], "perMod": c["perMod"],
                     "ok300": ok300, "ok150": got150 == c["expect"], "got300len": len(got300),
                     "cv2ok": cv300 == c["expect"]})
        if not ok300:
            fail.append(f'{c["tag"]}（{c["mode"]}）：300dpi 解出 {len(got300)} 字符，期望 {len(c["expect"])}')
    n = len(rows)
    ok300 = sum(1 for r in rows if r["ok300"])
    ok150 = sum(1 for r in rows if r["ok150"])
    per = sorted({r["perMod"] for r in rows})
    ver = sorted({r["v"] for r in rows})
    cvok = sum(1 for r in rows if r["cv2ok"])
    print(f"{n} 份纸 · zxing 300dpi {ok300}/{n} · 150dpi {ok150}/{n} · 码 v{ver[0]}—v{ver[-1]} · 每格 {per[0]}—{per[-1]}mm")
    print(f"  （同图 cv2 只读出 {cvok}/{n}——它的 QRCodeDetector 在高版本上不可靠，仅作记录）")
    out = {"n": n, "ok300": ok300, "ok150": ok150, "vMin": ver[0], "vMax": ver[-1],
           "perModMin": per[0], "perModMax": per[-1], "cv2ok": sum(1 for r in rows if r["cv2ok"]), "rows": rows}
    (ROOT / "work/p110/scan_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if fail:
        print("✗ " + "；".join(fail[:6]) + (f" 等 {len(fail)} 条" if len(fail) > 6 else ""))
        return 1
    print("✓ 每一张纸上的码，都能从渲染图里原样读回来")
    if ok150 < n:
        print(f"  （150dpi 只解出 {ok150}/{n}：低档扫描/传真下码偏小，这写在纸上的「缩印扫不出」里，不算失败）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
