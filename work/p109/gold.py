"""P109 金标：用 python-qrcode 锁死 version 与 mask=0 生成矩阵，供 cmp.js 比对。
   不锁 version 也能比，但那样只会比「谁选的版本不同」，比的就不是布局对不对了。"""
import qrcode, json, pathlib, sys
cases = {
  "tiny": "hello",
  "zh": "李琳菡 柔玉 荷玉 念着顺 粤语不撞耳",
  "m200": ("NZ2." + "abcdefghij" * 19 + ".5t"),
  "code": pathlib.Path("work/p107/code.txt").read_text().strip(),
  "big900": ("NZ2." + "0123456789abcdefghij" * 43 + ".aa"),
  # P110：纸上真的会出现的形状——网址 + 码。这一例是 v19，正是 cv2 解不出、zxing 2px/格能读的版本，
  # 留着它，是为了以后谁把 mask 或对齐图案改坏了，第一眼就能看见。
  "urllong": ("https://george351419-sys.github.io/naming-report/tie.html#c=NZ2."
               + "abcdefghij0123456789" * 35 + ".7k"),
}
out = {}
for k, t in cases.items():
    q = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_L,
                      box_size=1, border=0, mask_pattern=0)
    q.add_data(t, optimize=0)
    q.make(fit=True)
    m = q.get_matrix()
    out[k] = {"v": q.version, "text": t, "m": ["".join("1" if c else "0" for c in r) for r in m]}
    print(f"  {k:8s} len={len(t):4d} v={q.version}")
pathlib.Path("/tmp/gold.json").write_text(json.dumps(out))
print("写出 /tmp/gold.json", len(out), "例")
