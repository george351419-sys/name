# P106：生成三种勾选态的预览（未勾 / 勾两条 / 勾满）
import re, pathlib
root = pathlib.Path(__file__).resolve().parents[2]
src = (root/"web/_p105.html").read_text(encoding="utf-8")
keys = re.findall(r'data-k="([a-z_]+)"', src)
def tick(arr):
    js = ("<script>window.addEventListener('load',function(){["
          + ",".join("'%s'" % k for k in arr) + "].forEach(function(k){"
          "var b=document.querySelector('input[data-k=\"'+k+'\"]');"
          "if(b){b.checked=true;b.dispatchEvent(new Event('change'));}});});</script>")
    return src.replace("</body>", js + "</body>")
(root/"web/_p106_a.html").write_text(tick([]), encoding="utf-8")
(root/"web/_p106_b.html").write_text(tick(["k_ph", "k_cant"]), encoding="utf-8")
(root/"web/_p106_c.html").write_text(tick(keys), encoding="utf-8")
print("选项：", " ".join(keys))
