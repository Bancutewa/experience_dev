"""Benchmark canvas backgrounds on top of the real editor.transform command.

Runs from tool-reup-video/backend with its venv. Uses transform(ffmpeg_fn=...)
so the region-blur graph (precomputed masks) is exactly what production builds;
the canvas step is spliced in after it, where it would live.
"""
import statistics
import subprocess
import sys
import time
from pathlib import Path

from app.pipeline import editor

BENCH = Path(sys.argv[1])
MODE = sys.argv[2]  # "full" | "low"
REPS = int(sys.argv[3]) if len(sys.argv) > 3 else 3
W, H = 1080, 1920
SIGMA = 40  # background blur at 1920 tall

LAND = str(BENCH / "L_4_landscape.mp4")
PORT = r"C:\Users\trann_578w\Videos\4.mp4"
DUR = 23.2
REGIONS = [
    {"id": "sub", "x": 0.05, "y": 0.80, "width": 0.90, "height": 0.12,
     "startTime": 0, "endTime": DUR, "blurStrength": 15},
    {"id": "wm", "x": 0.75, "y": 0.04, "width": 0.20, "height": 0.08,
     "startTime": 0, "endTime": DUR, "blurStrength": 15},
]

COVER = f"crop='min(iw,ih*{W}/{H})':'min(ih,iw*{H}/{W})'"
FG = f"scale={W}:{H}:force_original_aspect_ratio=decrease,setsar=1"


def canvas_chain(src: str, kind: str) -> str:
    if kind == "black":
        return f"{src}{FG},pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black[vcanvas]"
    if kind == "blur":
        bg = f"{COVER},{editor.level_blur_filter(SIGMA, W, H)}"
    elif kind == "blur_naive":
        bg = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma={SIGMA}"
    else:
        raise ValueError(kind)
    return (
        f"{src}split[cb][cf];[cb]{bg},setsar=1[cbg];[cf]{FG}[cfg];"
        f"[cbg][cfg]overlay=(W-w)/2:(H-h)/2[vcanvas]"
    )


def splice(cmd: list[str], kind: str | None) -> list[str]:
    cmd = list(cmd)
    if MODE == "low":
        cmd[1:1] = ["-filter_complex_threads", "1"]
        cmd[-3:-3] = ["-threads", "2"]
    if kind is None:
        return cmd
    vmap_i = next(i + 1 for i, a in enumerate(cmd) if a == "-map")
    src = cmd[vmap_i]
    src = src if src.startswith("[") else f"[{src}]"
    chain = canvas_chain(src, kind)
    if "-filter_complex" in cmd:
        g = cmd.index("-filter_complex") + 1
        cmd[g] = cmd[g] + ";" + chain
    else:
        cmd[vmap_i - 1:vmap_i - 1] = ["-filter_complex", chain]
        vmap_i += 2
    cmd[vmap_i] = "[vcanvas]"
    return cmd


def run_case(name: str, src: str, regions, kind):
    times = []
    out = BENCH / f"R_{name}.mp4"

    def ffmpeg_fn(cmd, progress_fn=None):
        full = splice(cmd, kind)
        t = time.perf_counter()
        subprocess.run(full, check=True, capture_output=True)
        times.append(time.perf_counter() - t)

    for _ in range(REPS):
        editor.transform(src, str(out), aspect="", blur_regions=regions,
                         temp_dir=str(BENCH / "tmp"), ffmpeg_fn=ffmpeg_fn)
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,nb_read_packets", "-of", "csv=p=0", str(out)],
        capture_output=True, text=True).stdout.strip()
    size = out.stat().st_size / 1048576
    return name, statistics.median(times), min(times), max(times), size, probe


CASES = [
    ("P1_doc_goc_hien_tai", PORT, None, None),
    ("P2_doc_goc+blurvung", PORT, REGIONS, None),
    ("S1_ngang_hien_tai", LAND, None, None),
    ("S2_ngang+blurvung", LAND, REGIONS, None),
    ("S3_canvas_den", LAND, None, "black"),
    ("S4_canvas_blur", LAND, None, "blur"),
    ("S5_blurvung+canvas_den", LAND, REGIONS, "black"),
    ("S6_blurvung+canvas_blur", LAND, REGIONS, "blur"),
    ("S7_blurvung+blur_ngaytho", LAND, REGIONS, "blur_naive"),
]

print(f"mode={MODE} reps={REPS}")
print(f"{'case':28} {'median':>7} {'min':>6} {'max':>6} {'MB':>6}  w,h,frames")
for case in CASES:
    n, med, lo, hi, mb, probe = run_case(*case)
    print(f"{n:28} {med:6.2f}s {lo:5.2f}s {hi:5.2f}s {mb:6.2f}  {probe}", flush=True)
