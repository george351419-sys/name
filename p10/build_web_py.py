# -*- coding: utf-8 -*-
"""装配 Pyodide 版前端：把 bazi_core 与 lunar_python 打成一份 py_src.json。

产物：web/py_src.json  （{相对路径: 源码文本}）
装配后前端只需一次 fetch，把源码写进 Pyodide 的虚拟文件系统再 import。
"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "web")
PY = os.path.join(WEB, "py_src.json")

SOURCES = [
    (os.path.join(ROOT, "bazixiyong", "bazi_core"), "bazi_core"),
    (os.path.join(os.path.expanduser("~"), ".local/lib/python3.12/site-packages/lunar_python"), "lunar_python"),
]


def walk(src_root, pkg_name):
    out = {}
    for dirpath, dirnames, filenames in os.walk(src_root):
        dirnames[:] = [d for d in dirnames if d != "__pycache__" and not d.startswith(".")]
        for fn in filenames:
            if not (fn.endswith(".py") or fn.endswith(".json")):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, src_root)
            out[pkg_name + "/" + rel.replace(os.sep, "/")] = open(full, encoding="utf-8").read()
    return out


def main():
    bundle, stats = {}, {}
    for src, name in SOURCES:
        part = walk(src, name)
        stats[name] = len(part)
        bundle.update(part)
    with open(PY, "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False, separators=(",", ":"))
    kb = os.path.getsize(PY) / 1024
    print(f"写出 {PY}｜{len(bundle)} 个文件｜{kb:.0f} KB｜{stats}")


if __name__ == "__main__":
    main()
