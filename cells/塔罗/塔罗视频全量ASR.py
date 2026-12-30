# -*- coding: utf-8 -*-
"""从头到尾转写塔罗两个教学视频（月塔 5P + 阿绿 30P）。

## 为什么重新转
- `bilibili_subtitle` 只转每个 BV 的第 1 集（工具按 BV 缓存，不认 ?p=N）
- 归档 48/53 号当年用 84 个音频全量转写过并蒸馏成 md，但**原始转写稿没落盘**
- 主人要求「塔罗视频从头到尾做」→ 重新下载音频 + faster-whisper 全量转写

## 口径
- 月塔 BV1XkJpzDETq：5 集 / 30964 秒
- 阿绿 BV1dw411s78P：30 集 / 27312 秒
- 模型：faster-whisper small, cpu/int8, 中文, HF_ENDPOINT=https://hf-mirror.com
- 输出：每集一个 .txt（带时间戳），外加合并稿

## 用法
  python asr_full.py              # 全跑
  python asr_full.py --limit 2    # 先跑 2 集验通
"""
import sys
import os
import json
import time
import pathlib
import subprocess

sys.stdout.reconfigure(encoding="utf-8")
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

HERE = pathlib.Path(r"D:\dsh\home\botharness\bots\bot-853304d5993c4fbabc9424a4790eef97\memory\.botharness\tarot-asr")
AUDIO = HERE / "audio"
OUT = HERE / "transcripts"
AUDIO.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

VIDEOS = [
    ("BV1XkJpzDETq", "月塔78张详解", 5),
    ("BV1dw411s78P", "阿绿零基础30集", 30),
]

FFMPEG = r"D:\ffmpeg\bin\ffmpeg.exe"


def run(cmd, timeout=900):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout or "")[-1500:], (r.stderr or "")[-1500:]
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT"


def download(bv, page):
    """下载单集音频为 16k 单声道 wav（ASR 直接可用）。"""
    dst = AUDIO / ("%s_p%02d.wav" % (bv, page))
    if dst.exists() and dst.stat().st_size > 10000:
        return dst, "已存在"
    m4a = AUDIO / ("%s_p%02d.m4a" % (bv, page))
    # 1) yt-dlp 下音频
    cmd = ["yt-dlp", "--no-warnings", "-f", "bestaudio/best",
           "--playlist-items", str(page), "-o", str(m4a),
           "https://www.bilibili.com/video/%s?p=%d" % (bv, page)]
    code, so, se = run(cmd, timeout=600)
    if code != 0 or not m4a.exists():
        return None, "下载失败 rc=%d %s" % (code, se[-200:])
    # 2) ffmpeg 转 16k wav
    cmd2 = [FFMPEG, "-y", "-loglevel", "error", "-i", str(m4a),
            "-ar", "16000", "-ac", "1", str(dst)]
    code2, so2, se2 = run(cmd2, timeout=300)
    if code2 != 0 or not dst.exists():
        return None, "转wav失败 %s" % se2[-200:]
    try:
        m4a.unlink()   # 删临时，只留 wav
    except Exception:
        pass
    return dst, "OK %.1fMB" % (dst.stat().st_size / 1048576)


def transcribe(wav, txt):
    if txt.exists() and txt.stat().st_size > 500:
        return "已存在"
    from faster_whisper import WhisperModel
    global _model
    if "_model" not in globals():
        _model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, info = _model.transcribe(str(wav), language="zh", beam_size=5,
                                       vad_filter=True)
    lines = []
    for s in segments:
        lines.append("[%02d:%02d:%02d] %s" % (
            int(s.start) // 3600, (int(s.start) % 3600) // 60, int(s.start) % 60,
            s.text.strip()))
    txt.write_text("\n".join(lines), encoding="utf-8")
    return "%d 段 / %d 字" % (len(lines), sum(len(l) for l in lines))


def main():
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
    total_done = 0
    log = []
    for bv, label, npages in VIDEOS:
        print("=" * 70)
        print("%s（%s，%d 集）" % (label, bv, npages))
        print("=" * 70)
        for p in range(1, npages + 1):
            if limit and total_done >= limit:
                print("  --limit %d 到，停" % limit)
                break
            t0 = time.time()
            wav, msg = download(bv, p)
            if wav is None:
                print("  P%-2d 下载: %s" % (p, msg))
                log.append({"bv": bv, "p": p, "status": "download_fail", "msg": msg})
                continue
            txt = OUT / ("%s_p%02d.txt" % (bv, p))
            tmsg = transcribe(wav, txt)
            print("  P%-2d %s → %s  (%.0f 秒)" % (p, msg, tmsg, time.time() - t0))
            log.append({"bv": bv, "p": p, "status": "ok",
                        "audio": msg, "transcript": tmsg,
                        "bytes": txt.stat().st_size})
            total_done += 1
        (HERE / "asr_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1),
                                           encoding="utf-8")
    print()
    print("完成 %d 集，日志 asr_log.json" % total_done)
    ok = [x for x in log if x["status"] == "ok"]
    fail = [x for x in log if x["status"] != "ok"]
    print("  成功 %d / 失败 %d" % (len(ok), len(fail)))


if __name__ == "__main__":
    main()
