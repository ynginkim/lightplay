"""segcache: fast, cached renders for footage edits (phone-video cuts, burned-in subtitles,
title cards, SFX). Import it from a project's render script, with S the adapter's scripts folder:

    sys.path.insert(0, "<S>")
    import segcache as sc

The pipeline it supports:
  1. every segment is encoded ONCE, at delivery quality, with its own subtitles burned in;
  2. the segments are joined by stream copy (identical encoder settings make that legal);
  3. the mix is muxed onto the joined video with -c:v copy.
There is no second full-length encode. A segment's file is named by a hash of its whole
ffmpeg job (inputs with size/mtime, filter graph, frame count, encoder), so an unchanged
segment is reused and switching back to an earlier version costs nothing. Segments encode
in parallel; subtitle images are cached by (renderer code, style, text) and drawn in parallel.

Measured on a 2-min edit (16 segments, 35 subtitle lines, M2 Pro, see edit-footage
references/render.md): cold render 186 s -> 87 s, one subtitle line edited 85 s -> 13 s,
audio-only 85 s -> 4 s.

concat_copy() probes every segment first and refuses to join files whose stream parameters
differ (a full-range phone clip in one segment once changed the stream mid-file), or whose
sound is not exactly as long as its frames (the join then drifts: 158 ms over 10 segments).
The check reads the finished files only, so it does not change any segment's cache name.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

COLOR = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
# All segments of one output must share the same encoder list, or the stream-copy join breaks.
VENC_FINAL = ["-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", *COLOR]
VENC_PREVIEW = ["-c:v", "libx264", "-crf", "26", "-preset", "veryfast", "-pix_fmt", "yuv420p", *COLOR]
AENC_SEG = ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]
# End every segment's picture chain with this. scale converts range and matrix for real;
# setparams only relabels transfer and primaries. ffmpeg 8 takes the colour tags from the
# frames and ignores COLOR above when they differ (a JPEG came out untagged, a generated clip
# as sRGB), and the join check then refuses the segment. HDR must already be converted to SDR
# (prepare-footage): this relabels, it does not tone-map.
SDR_TAIL = ("scale=out_range=tv:out_color_matrix=bt709,format=yuv420p,"
            "setparams=color_primaries=bt709:color_trc=bt709")
UNTAGGED = {None, "", "unknown", "unspecified"}


def sdr_head(color_space, width, height):
    """The filter prefix to put first in a video chain before SDR_TAIL. It tags an untagged HD clip as BT.709,
    because ffmpeg reads a clip with no colour matrix tag as BT.601. Photos never take it: JPEG is BT.601."""
    hd = bool(width and height) and (max(width, height) >= 1280 or min(width, height) > 576)
    return "setparams=colorspace=bt709," if color_space in UNTAGGED and hd else ""


def audio_fit(frames, fps, rate=48000):
    """The filter that ends a segment's sound chain: exactly frames/fps seconds at rate, padded or cut."""
    return f"aresample={rate},apad,atrim=end_sample={round(frames * rate / fps)}"


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r


def default_workers():
    """Concurrent segment encodes. x264 already threads across cores, so 2 is enough:
    cold 16-segment render on a 10-core M2 Pro took 76 s with 1, 69 s with 2, 71 s with 3 or 4."""
    return 2 if (os.cpu_count() or 4) >= 6 else 1


# ---------- subtitles ----------

def _draw_job(job):
    draw, text, style, path = job
    import numpy as np
    from PIL import Image
    rgba = draw(text, style)
    ys, xs = np.nonzero(rgba[..., 3] > 0.004)
    if not ys.size:
        raise ValueError(f"draw() left no ink for {text!r} ({style}): check the font and the style")
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    x0 -= x0 % 2
    y0 -= y0 % 2                       # even offsets keep yuv420p chroma aligned
    crop = (np.clip(rgba[y0:y1, x0:x1], 0, 1) * 255 + 0.5).astype("uint8")
    png, where = Path(path), Path(path).with_suffix(".json")
    Image.fromarray(crop, "RGBA").save(png.with_suffix(".tmp.png"))
    where.with_suffix(".tmp.json").write_text(json.dumps([int(x0), int(y0)]))
    png.with_suffix(".tmp.png").replace(png)
    where.with_suffix(".tmp.json").replace(where)


def _placed(png):
    try:
        return json.loads(png.with_suffix(".json").read_text()) if png.exists() else None
    except (OSError, ValueError):
        return None


def subtitle_pngs(lines, draw, cache_dir, code_files=(), workers=4):
    """lines: [(text, style)]. draw(text, style) returns a float RGBA array (H, W, 4) in 0..1 at
    the output frame size; it must be a top-level function of an importable module, because it
    runs in worker processes. Worker processes re-import the calling script on macOS, so the
    script's top level must be guarded with `if __name__ == "__main__":`, or the pool breaks
    with BrokenProcessPool. Returns ([(png, x, y)] one per line cropped to the ink, number drawn).
    A file is named by a hash of code_files (the renderer's source), style and text, so editing
    one line redraws one image and editing the renderer redraws all of them."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    code = hashlib.sha1(b"".join(Path(f).read_bytes() for f in code_files)).hexdigest()[:10]
    jobs, pngs = {}, []
    for text, style in lines:
        if not str(text).strip():
            sys.exit(f"subtitle line is empty ({style!r}): remove it or give it text")
        png = cache_dir / (hashlib.sha1(f"{code}|{style}|{text}".encode()).hexdigest()[:16] + ".png")
        if _placed(png) is None:
            jobs[png] = (draw, text, style, str(png))
        pngs.append(png)
    if jobs:
        with ProcessPoolExecutor(min(workers, len(jobs))) as ex:
            list(ex.map(_draw_job, jobs.values()))
    return [(p, *_placed(p)) for p in pngs], len(jobs)


def overlay_subs(inputs, graph, video, cues, start, fps, scale=1.0, fade=0.10):
    """Append subtitle overlays to one segment's job. cues: [(png, x, y, t0, t1)] in timeline
    seconds, start: the segment's timeline start, video: the label of its picture.
    Each image is read only while it is on screen (-loop 1 -t <duration>): looping a PNG
    without -t decodes it for the whole input and made a 35-line burn take 8 min instead of
    10 s. Times snap to the frame grid so a fade starts on a frame. Returns the last label."""
    k0, last = inputs.count("-i"), video
    for k, (png, x, y, t0, t1) in enumerate(cues):
        r0 = max(0, round((t0 - start) * fps)) / fps
        r1 = round((t1 - start) * fps) / fps
        if r1 <= r0:
            sys.exit(f"subtitle {png} at {t0}..{t1}s ends before its segment starts at {start}s")
        inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{r1 - r0 + 0.05:.3f}", "-i", str(png)]
        fd = min(fade, (r1 - r0) / 3)
        shrink = f"scale=iw*{scale}:ih*{scale}," if scale != 1 else ""
        graph.append(f"[{k0 + k}:v]format=rgba,{shrink}setpts=PTS-STARTPTS+{r0:.4f}/TB,"
                     f"fade=t=in:st={r0:.4f}:d={fd:.3f}:alpha=1,"
                     f"fade=t=out:st={r1 - fd:.4f}:d={fd:.3f}:alpha=1[sub{k}]")
        graph.append(f"[{last}][sub{k}]overlay={int(x * scale)}:{int(y * scale)}:eof_action=pass:"
                     f"enable='between(t,{r0:.4f},{r1:.4f})'[ov{k}]")
        last = f"ov{k}"
    return last


# ---------- segments ----------

def _signature(job, venc):
    deps = []
    for a in job["inputs"]:
        if isinstance(a, (str, Path)) and os.path.isfile(a):
            st = os.stat(a)
            deps.append([str(a), st.st_size, st.st_mtime_ns])
    blob = json.dumps([[str(a) for a in job["inputs"]], job["graph"], job["frames"], venc,
                       deps, job.get("extra")], ensure_ascii=False)
    return hashlib.sha1(blob.encode()).hexdigest()[:12]


def encode_segment(job, out_dir, venc, force=False, keep=3):
    """job: {name, inputs, graph, video, audio, frames[, extra]}. graph is a list of filter
    strings whose outputs are [video] and [audio]. Returns (path, rebuilt)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = job["name"]
    out = out_dir / f"{name}.{_signature(job, venc)}.mov"
    if out.exists() and not force:
        os.utime(out)
        return out, False
    fc = out.with_suffix(".fc.txt")
    fc.write_text(";".join(job["graph"]))
    part = out.with_name(out.stem + ".part.mov")    # a killed render never looks finished
    run(["ffmpeg", "-v", "error", "-y", *job["inputs"], "-filter_complex_script", fc,
         "-map", f"[{job['video']}]", "-map", f"[{job['audio']}]", "-frames:v", job["frames"],
         *venc, *AENC_SEG, part])
    part.replace(out)
    mine = re.compile(re.escape(name) + r"\.[0-9a-f]{12}\.mov")
    old = sorted((p for p in out_dir.iterdir() if mine.fullmatch(p.name)),
                 key=lambda p: p.stat().st_mtime, reverse=True)[keep:]
    for p in old:                                    # keep a few versions for A/B, drop the rest
        p.unlink()
        p.with_suffix(".fc.txt").unlink(missing_ok=True)
    return out, True


def encode_segments(jobs, out_dir, venc, workers=None, force=False):
    """Encode jobs in parallel; returns [(path, rebuilt)] in job order."""
    with ThreadPoolExecutor(workers or default_workers()) as ex:
        return list(ex.map(lambda j: encode_segment(j, out_dir, venc, force), jobs))


JOIN_KEYS = {
    "video": ("codec_name", "profile", "width", "height", "pix_fmt", "color_range", "color_space",
              "color_transfer", "color_primaries", "r_frame_rate", "time_base", "sample_aspect_ratio"),
    "audio": ("codec_name", "sample_fmt", "sample_rate", "channels"),
}


def stream_params(path):
    """The parameters a stream-copy join needs to be equal, per stream kind."""
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type," + ",".join(sorted(set(JOIN_KEYS["video"] + JOIN_KEYS["audio"]))),
             "-of", "json", path])
    found = {}
    for st in json.loads(r.stdout)["streams"]:
        kind = st.get("codec_type")
        if kind in JOIN_KEYS and kind not in found:
            found[kind] = {k: st.get(k) for k in JOIN_KEYS[kind]}
    return found


def stream_spans(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,start_time,duration", "-of", "json", path])
    return {st["codec_type"]: (_seconds(st.get("start_time")), _seconds(st.get("duration")))
            for st in json.loads(r.stdout)["streams"]}


def _seconds(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def stream_durations(path):
    return {kind: d for kind, (_, d) in stream_spans(path).items() if d is not None}


def check_joinable(files):
    """Exit with the differing fields when the files cannot be joined by stream copy.
    Returns the shared parameters when they can."""
    files = [Path(f) for f in files]
    if not files:
        sys.exit("check_joinable: no files")
    first = stream_params(files[0])
    bad = []
    for f in files[1:]:
        cur = stream_params(f)
        for kind in sorted(set(first) | set(cur)):
            a, b = first.get(kind), cur.get(kind)
            if a is None or b is None:
                bad.append(f"{f.name}: {kind} stream {'missing' if b is None else 'extra'}")
                continue
            for k in JOIN_KEYS[kind]:
                if a[k] != b[k]:
                    bad.append(f"{f.name}: {kind}.{k} {b[k]} != {a[k]} ({files[0].name})")
    for f in files:
        spans = stream_spans(f)
        if any(None in span for span in spans.values()):
            bad.append(f"{f.name}: a stream has no start time or duration")
        elif "audio" in spans and "video" in spans:
            (a0, ad), (v0, vd) = spans["audio"], spans["video"]
            if abs(a0 - v0) > 0.001 or abs(ad - vd) > 0.001:
                bad.append(f"{f.name}: audio {a0:.4f}s+{ad:.4f}s != video {v0:.4f}s+{vd:.4f}s;"
                           " end the sound chain with audio_fit(frames, fps)")
    if bad:
        sys.exit("segments cannot be joined by stream copy:\n  " + "\n  ".join(bad)
                 + "\nRe-encode the odd segments with the same VENC and fps, ending the picture chain"
                 + " with SDR_TAIL (" + SDR_TAIL + ").")
    return first


def concat_copy(files, out, check=True):
    """Join segment files without re-encoding (all must share one encoder setting).
    check=True first runs check_joinable() on them."""
    if check:
        check_joinable(files)
    out = Path(out)
    lst = out.with_suffix(".txt")
    quoted = (str(Path(f).resolve()).replace("'", "'\\''") for f in files)
    lst.write_text("".join(f"file '{q}'\n" for q in quoted))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    return out


def mux(video, audio, out, abitrate="256k"):
    """Final file: the joined picture copied as is, the mix encoded to AAC."""
    run(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", abitrate, "-movflags", "+faststart",
         "-shortest", out])
    return out


def build_if_changed(out, deps, cmd):
    """Run a generator (a title-card script, say) only when one of deps changed since its last
    run. Small files are compared by content, large ones by size and mtime."""
    out = Path(out)
    h = hashlib.sha1()
    for d in map(Path, deps):
        st = d.stat()
        h.update(d.read_bytes() if st.st_size < 4 << 20 else f"{st.st_size}:{st.st_mtime_ns}".encode())
    stamp = out.with_name(out.name + ".sig")
    if out.exists() and stamp.exists() and stamp.read_text() == h.hexdigest():
        return False
    run(cmd)
    stamp.write_text(h.hexdigest())
    return True
