#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""七下 unit01 云端产物自检：6 课 × 4 文件，逐项核验，失败即非零退出。"""
import hashlib
import json
import os
import subprocess
import sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
AUD = os.path.join(ROOT, "results", "7b", "unit01", "audio")
VID = os.path.join(ROOT, "results", "7b", "unit01", "video")
KEYS = ["U01_Lesson1", "U01_Lesson2", "U01_Lesson3", "U01_Lesson4",
        "U01_Lesson5", "U01_CX"]
NEED = ["视频.mp4", "音频.mp3", "封面.png", "封面_宽屏.png"]


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "default=nw=1:nk=1", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    bad = []
    print("== 七下 unit01 云端产物自检（6 课 × 4 文件）==", flush=True)
    for k in KEYS:
        pack = os.path.join(VID, k)
        errs = []
        for f in NEED:
            if not os.path.isfile(os.path.join(pack, f)):
                errs.append("缺 " + f)
        if errs:
            bad.append((k, errs))
            print("  ✗ %-14s %s" % (k, "; ".join(errs)), flush=True)
            continue
        mp4, mp3 = os.path.join(pack, "视频.mp4"), os.path.join(pack, "音频.mp3")
        d = dur(mp4)
        dec = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-f", "null", "-"],
                             capture_output=True)
        tl = json.load(open(os.path.join(AUD, k + ".timeline.json"), encoding="utf-8"))
        if abs(d - tl["total"]) > 1.0:
            errs.append("时长 %.1f vs timeline %.1f" % (d, tl["total"]))
        if abs(dur(mp3) - tl["total"]) > 1.0:
            errs.append("音频时长不符")
        if dec.returncode:
            errs.append("全帧解码失败")
        if sha(mp3) != sha(os.path.join(AUD, k + ".mp3")):
            errs.append("音频 sha256 与源不一致")
        if Image.open(os.path.join(pack, "封面.png")).size != (1080, 1920):
            errs.append("竖版封面尺寸错")
        if Image.open(os.path.join(pack, "封面_宽屏.png")).size != (1920, 1080):
            errs.append("宽屏封面尺寸错")
        n = len(tl["timeline"])
        if errs:
            bad.append((k, errs))
            print("  ✗ %-14s %6.1fs %2d句  %s" % (k, d, n, "; ".join(errs)), flush=True)
        else:
            print("  ✓ %-14s %6.1fs %2d句  4文件/解码/音画/双封面 全过" % (k, d, n), flush=True)
    print("\n%s  通过 %d / %d 课" % ("✅" if not bad else "❌", len(KEYS) - len(bad), len(KEYS)), flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
