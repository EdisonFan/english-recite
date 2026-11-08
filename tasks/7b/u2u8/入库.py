#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 results/7b/video/ 的 42 课四件套铺到七下正式目录（U2–U8）。U1 不动。"""
import json
import os
import shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
VID = os.path.join(ROOT, "results", "7b", "video")
PREF = os.path.join(ROOT, "冀教版", "冀教版七年级英语下册(2025春版)")
DATA = json.load(open(os.path.join(os.path.dirname(__file__), "data_7b_u2u8.json"), encoding="utf-8"))
ZHU = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八"}
ZHL = ["第一课", "第二课", "第三课", "第四课", "第五课", "单元拓展"]
NEED = ["视频.mp4", "音频.mp3", "封面.png", "封面_宽屏.png"]

n = 0
for les in DATA["lessons"]:
    k = les["key"]
    un = les["unit"]
    idx = 5 if k.endswith("CX") else int(k.split("Lesson")[1]) - 1
    dest = os.path.join(PREF, "第%s单元" % ZHU[un], ZHL[idx])
    os.makedirs(dest, exist_ok=True)
    for f in NEED:
        shutil.copyfile(os.path.join(VID, k, f), os.path.join(dest, f))
    n += 1
print("  已铺 %d 课到 %s（U1 保持不动）" % (n, PREF))
