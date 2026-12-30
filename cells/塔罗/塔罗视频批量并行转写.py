# -*- coding: utf-8 -*-
"""塔罗+其余七份奇门视频：批量并行转写（备用，不自动跑）。

## 用法
  python asr_parallel.py --videos tarot      # 只跑塔罗（月塔5+阿绿30）
  python asr_parallel.py --videos all        # 跑全部9份（默认）
  python asr_parallel.py --videos all --workers 3

## 设计
- **下载并行**：网络 IO，线程池，每个 worker 下载自己分到的集
- **转写并行**：CPU 密集，进程池，每个 worker 独立加载模型（内存隔离）
- **并发 3**：15GB 内存 / 每进程约 1.2GB，留余量；机器 6 核 12 线程
- **断点续跑**：已下载/已转写的自动跳过（文件存在即跳过）
- **可中断**：Ctrl-C 停，已产出的保留，下次续跑

## 不自动启动——等主人说「开始」再跑
"""
import sys
import os
import json
import time
import pathlib
import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed

sys.stdout.reconfigure(encoding="utf-8")
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

HERE = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness\tarot-asr")
AUDIO = HERE / "audio"
OUT = HERE / "transcripts"
AUDIO.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)
FFMPEG = r"D:\ffmpeg\bin\ffmpeg.exe"

# 全部视频（9份）。龙女 BV1R64y1F7QW 已在归档完整，不在此列。
ALL = [
    ("BV1XkJpzDETq", "塔罗月塔78张详解", 5),
    ("BV1dw411s78P", "塔罗阿绿零基础30集", 30),
    ("BV1EoWt63EZ7", "奇门正缘/阴盘终身局", 1),
    ("BV1jG411q7ix", "奇门王道长·神奇之门", 3),
    ("BV1SNW5euEAS", "奇门雨霖·0基础到职业", 52),
    ("BV1xKfuBjEWH", "奇门自学入门·排盘+案例", 40),
    ("BV1ar421p7kw", "奇门掀翻玄学桌子", 1),
    ("BV1E6wreyEXs", "奇门阳盘进阶班", 29),
    ("BV1kQ4y1B7Af", "奇门奇门入门进阶篇", 30),
]
TAROT_BVS = {"BV1XkJpzDETq", "BV1dw411s78P"}


def select(videos):
    if videos == "tarot":
        return [v for v in ALL if v[0] in TAROT_BVS]
    return list(ALL)


# ---- 下载（线程，网络IO）----
def download(bv, page):
    dst = AUDIO / ("%s_p%02d.wav" % (bv, page))
    if dst.exists() and dst.stat().st_size > 10000:
        return dst, "已存在"
    m4a = AUDIO / ("%s_p%02d.m4a" % (bv, page))
    cmd = ["yt-dlp", "--no-warnings", "-f", "bestaudio/best",
           "--playlist-items", str(page), "-o", str(m4a),
           "https://www.bilibili.com/video/%s?p=%d" % (bv, page)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600,
                           encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return None, "下载超时"
    if r.returncode != 0 or not m4a.exists():
        return None, "下载失败 %s" % (r.stderr or "")[-150:]
    cmd2 = [FFMPEG, "-y", "-loglevel", "error", "-i", str(m4a),
            "-ar", "16000", "-ac", "1", str(dst)]
    r2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=300,
                       encoding="utf-8", errors="replace")
    if r2.returncode != 0 or not dst.exists():
        return None, "转wav失败 %s" % (r2.stderr or "")[-150:]
    try:
        m4a.unlink()
    except Exception:
        pass
    return dst, "OK %.1fMB" % (dst.stat().st_size / 1048576)


# ---- 转写（进程，CPU密集，模型隔离）----
def transcribe_worker(wav_name):
    wav = AUDIO / wav_name
    txt = OUT / (wav_name.replace(".wav", ".txt"))
    if txt.exists() and txt.stat().st_size > 500:
        return txt.name, "已存在"
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(wav), language="zh", beam_size=5,
                                      vad_filter=True)
    lines = ["[%02d:%02d:%02d] %s" % (
        int(s.start) // 3600, (int(s.start) % 3600) // 60, int(s.start) % 60,
        s.text.strip()) for s in segments]
    txt.write_text("\n".join(lines), encoding="utf-8")
    return txt.name, "%d段/%d字" % (len(lines), sum(len(l) for l in lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", choices=["tarot", "all"], default="all")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--phase", choices=["download", "transcribe", "all"], default="all")
    args = ap.parse_args()

    vids = select(args.videos)
    tasks = [(bv, label, n) for bv, label, n in vids]
    all_tasks = []
    for bv, label, n in tasks:
        for p in range(1, n + 1):
            all_tasks.append((bv, label, p))
    print("共 %d 个视频、%d 集待处理，并发 %d" % (len(vids), len(all_tasks), args.workers))

    t0 = time.time()
    done = fail = 0
    if args.phase in ("download", "all"):
        print("\n=== 阶段1：下载音频（并行）===")
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(download, bv, p): (bv, label, p) for bv, label, p in all_tasks}
            for f in as_completed(futs):
                bv, label, p = futs[f]
                wav, msg = f.result()
                if wav:
                    done += 1
                    print("  ↓ %s %s P%d %s" % (label, bv, p, msg))
                else:
                    fail += 1
                    print("  ✗ %s %s P%d %s" % (label, bv, p, msg))

    if args.phase in ("transcribe", "all"):
        wavs = [(AUDIO / ("%s_p%02d.wav" % (bv, p))).name for bv, label, p in all_tasks
                if (AUDIO / ("%s_p%02d.wav" % (bv, p))).exists()]
        print("\n=== 阶段2：转写（%d 个音频，进程池）===" % len(wavs))
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(transcribe_worker, w): w for w in wavs}
            for f in as_completed(futs):
                name, msg = f.result()
                done += 1
                print("  ↑ %s %s" % (name, msg))

    print("\n完成：成功 %d / 失败 %d，用时 %.1f 分钟" % (done, fail, (time.time() - t0) / 60))
    print("转写稿目录：%s" % OUT)


if __name__ == "__main__":
    main()
