"""Locate videos and the app-data folder in a day dump, whatever the layout.

Layouts seen so far (all supported):
  <day>/Videos/*.mp4                 + <day>/com.blink.blinkfocos/files     (from 2026-03-21; source videos in Videos)
  <day>/DCIM/XbotGo/*.mp4            + <day>/Android/data/com.blink.blinkfocos/files   (2026-03-05 .. 10-12)
  <day>/Internal shared storage/...  (older; found by walking)
"""
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
from xbotgo_core import xb_env  # helper programs in utils\ on PATH
import os, re

VIDEO_RE = re.compile(r'^(\d{4}-\d{2}-\d{2}-\d{2}-\d{2}-\d{2})_(\d{13})\.mp4$', re.I)


def _resolve_day(day):
    if os.path.exists(day):
        return day
    cand = os.path.join(getattr(xb_env, "INPUT", "input"), day)
    if os.path.exists(cand):
        return cand
    cand2 = os.path.join(getattr(xb_env, "ROOT", "."), "input", day)
    if os.path.exists(cand2):
        return cand2
    return day


def find_video_dir(day):
    """Directory that holds the <date>-<time>_<epochms>.mp4 sources (the .pending-* stubs never match).
    Prioritizes recorder phone and videos folders over monitor phone dumps."""
    day = _resolve_day(day)
    candidates = []
    for dirpath, dirnames, files in os.walk(day):
        if any(VIDEO_RE.match(f) for f in files):
            candidates.append(dirpath)
    if not candidates:
        return None

    def video_score(c):
        parts = [p.lower() for p in c.replace("\\", "/").split("/")]
        score = 0
        if "recorder" in parts:
            score += 1000
        if "dump" in parts:
            score += 100
        if "videos" in parts or "dcim" in parts:
            score += 50
        if "monitor" in parts:
            score -= 1000
        return score

    candidates.sort(key=video_score, reverse=True)
    return candidates[0]


def find_appdir(day):
    """Locate recorder phone app-data folder (containing XbotLog / time.txt),
    supporting both new input layout (recorder/dump, optional monitor/dump) and legacy layouts."""
    day = _resolve_day(day)
    candidates = []
    for dirpath, dirnames, files in os.walk(day):
        is_files = os.path.basename(dirpath) == "files"
        parent = os.path.basename(os.path.dirname(dirpath))
        has_xbotlog = "XbotLog" in dirnames or os.path.isdir(os.path.join(dirpath, "XbotLog"))
        has_timetxt = any(f.endswith("time.txt") for f in files)
        if (is_files and (parent == "com.blink.blinkfocos" or "dump" in dirpath.replace("\\", "/").split("/"))) or has_xbotlog or has_timetxt:
            candidates.append(dirpath)
    if not candidates:
        return None

    def appdir_score(c):
        parts = [p.lower() for p in c.replace("\\", "/").split("/")]
        score = 0
        if "recorder" in parts:
            score += 1000
        if "dump" in parts:
            score += 100
        if "monitor" in parts:
            score -= 1000
        xlog = os.path.join(c, "XbotLog") if not c.endswith("XbotLog") else c
        if os.path.isdir(xlog):
            score += 200
            try:
                if any(f.endswith("-xbot_log.txt") for f in os.listdir(xlog)):
                    score += 500
            except Exception:
                pass
        if os.path.basename(c) == "files":
            score += 50
            if os.path.basename(os.path.dirname(c)) == "com.blink.blinkfocos":
                score += 50
        return score

    candidates.sort(key=appdir_score, reverse=True)
    best = candidates[0]
    if os.path.isdir(os.path.join(best, "files")):
        best = os.path.join(best, "files")
    return best


def list_videos(day, names=None):
    day = _resolve_day(day)
    d = find_video_dir(day)
    if d is None:
        raise SystemExit(f"no XbotGo videos (<date>_<epochms>.mp4) under {day}")
    fs = sorted(f for f in os.listdir(d) if VIDEO_RE.match(f))
    if names:
        fs = [f for f in names if f in fs] if all(n in fs for n in names) else names
    return d, fs
