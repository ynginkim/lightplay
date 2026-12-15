#!/usr/bin/env python3
"""Edit render: copy this folder to <project>/edit/, write edl.json and subtitles.json, then run

  python3 <project>/edit/render.py --scripts "$S" [--preview] [--lufs -14] [--mix <wav>]

($S may also come from the SHOWREEL_SCRIPTS environment variable.) It reads edit/edl.json,
edit/subtitles.json and every footage/*.json manifest, builds one ffmpeg job per segment
(picture, sound exactly frames/fps long, burned-in subtitles), encodes only the changed
segments, joins them by stream copy, mixes the joined sound with the music in two-pass
loudnorm and muxes. Outputs:

  edit/build/final/cat.mov    joined picture with each segment's own sound
  audio/mix.wav               the final mix, the audio input of finish.py
  edit/build/final/edit.mp4   picture plus mix, for watching

--preview encodes at half size with VENC_PREVIEW into edit/build/preview/ (mix included).
--mix <wav> skips the mix and puts that file under the joined picture instead (a motion video whose
mix.py already made audio/mix.wav, with engine renders and generated clips as the segments).

edl.json
  {"fps": 30, "size": [1920, 1080], "mute": false, "rules": ["..."],
   "music": {"file": "audio/music/bgm.wav", "start": 0, "gain_db": 0, "duck": true},
   "segments": [{"id": "s01", "kind": "shot", "src": "<manifest id or project path>",
                 "in": 12.0, "out": 18.4, "keep": [[12.0, 14.1], [14.9, 18.4]],
                 "frames": null, "gain_db": 0, "mute": false, "note": "..."}]}
  kind is shot, photo, generated or card; a file's type decides how it is read. keep lists the
  source ranges a jump cut leaves (default [in, out]); each range is snapped to whole frames.
  frames overrides the length (the last frame holds, the sound pads with silence).
  gain_db and mute act in the mix only, so changing them re-encodes no segment. A top-level
  mute is the default for every segment (the music branch: only the segments you unmute keep
  their own sound). rules is the user's placement preferences, for people and the storyboard.
subtitles.json
  [{"seg": "s01", "t0": 12.3, "t1": 13.9, "text": "...", "style": "sub"}]
  t0 and t1 are seconds of the segment's source, so jump cuts move them with the picture.
  subs.py draws them; edit its STYLES for the look.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from collections import namedtuple
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FADE = 0.012


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(map(str, cmd[:12]))} ...\n{r.stderr[-2000:]}")
    return r


def load_items():
    items = {}
    for f in sorted((ROOT / "footage").glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            items.update({x["id"]: x for x in data["items"]})
    return items


def source(seg, items):
    src = seg.get("src")
    if not src:
        sys.exit(f"{seg['id']}: no src yet (a generated slot is filled by generate-clips)")
    item = items.get(src)
    paths = [item.get("norm"), item["path"]] if item else [src]
    for p in filter(None, paths):
        path = Path(p) if Path(p).is_absolute() else ROOT / p
        if path.exists():
            return path
    sys.exit(f"{seg['id']}: file not found: {paths}")


def to_local(t, parts):
    acc = 0.0
    for a, d in parts:
        if t < a:
            return acc
        if t <= a + d:
            return acc + t - a
        acc += d
    return acc


Segment = namedtuple("Segment", "job frames to_local")


def segment_job(seg, items, fps, size, sc, footage):
    path = source(seg, items)
    info = footage.probe_file(path, "shot")
    if info.get("error"):
        sys.exit(f"{seg['id']}: cannot read {path}: {info['error']}")
    w, h = size
    fit = (f"scale={w}:{h}:flags=lanczos:force_original_aspect_ratio=decrease,"
           f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1")
    hold = f"fps={fps},tpad=stop_mode=clone:stop=-1,{sc.SDR_TAIL}"
    silence = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    frames = footage.segment_frames(seg, fps, info["kind"])
    if info["kind"] == "image":
        start = float(seg.get("in", 0.0))
        inputs = ["-loop", "1", "-framerate", str(fps), "-t", f"{frames / fps + 0.1:.3f}", "-i", str(path), *silence]
        graph = [f"[0:v]{fit},{hold}[v]", f"[1:a]{sc.audio_fit(frames, fps)}[a]"]
        return Segment({"name": seg["id"], "inputs": inputs, "graph": graph, "video": "v", "audio": "a",
                        "frames": str(frames)}, frames, lambda t: t - start)
    parts = footage.kept_ranges(seg, fps)
    start, end = parts[0][0], max(a + d for a, d in parts)
    inputs = ["-ss", f"{start:.4f}", "-t", f"{end - start + 0.1:.4f}", "-i", str(path)]
    sound = bool(info.get("has_audio"))
    if not sound:
        inputs += silence
    graph, pairs = [], ""
    for k, (a, d) in enumerate(parts):
        t0 = a - start
        graph.append(f"[0:v]trim=start={t0:.4f}:duration={d:.4f},setpts=PTS-STARTPTS[v{k}]")
        pairs += f"[v{k}]"
        if sound:
            graph.append(f"[0:a]atrim=start={t0:.4f}:duration={d:.4f},asetpts=PTS-STARTPTS,aresample=48000,"
                         f"aformat=channel_layouts=stereo,afade=t=in:d={FADE},afade=t=out:st={d - FADE:.4f}:d={FADE}[a{k}]")
            pairs += f"[a{k}]"
    head = sc.sdr_head(info.get("color_space"), info.get("width"), info.get("height"))
    graph.append(f"{pairs}concat=n={len(parts)}:v=1:a={int(sound)}[vc]" + ("[ac]" if sound else ""))
    graph.append(f"[vc]{head}{fit},{hold}[v]")
    graph.append(f"[{'ac' if sound else '1:a'}]{sc.audio_fit(frames, fps)}[a]")
    return Segment({"name": seg["id"], "inputs": inputs, "graph": graph, "video": "v", "audio": "a",
                    "frames": str(frames)}, frames, lambda t: to_local(t, parts))


def loudnorm_json(stderr):
    return json.loads(stderr[stderr.rfind("{"):stderr.rfind("}") + 1])


def mix(cat, edl, segs, counts, fps, lufs, out, sc):
    total = sum(counts)
    default_mute = bool(edl.get("mute"))
    gates, t = [], 0
    for seg, n in zip(segs, counts):
        span = f"enable='gte(t,{t / fps:.4f})*lt(t,{(t + n) / fps:.4f})'"
        if seg.get("mute", default_mute):
            gates.append(f"volume=0:{span}")
        elif seg.get("gain_db"):
            gates.append(f"volume={seg['gain_db']}dB:{span}")
        t += n
    inputs = ["-i", cat]
    graph = [f"[0:a]{','.join(gates) or 'anull'}[voice]"]
    music = edl.get("music") or {}
    if music.get("file"):
        bed = Path(music["file"]) if Path(music["file"]).is_absolute() else ROOT / music["file"]
        if not bed.exists():
            sys.exit(f"music file not found: {bed}")
        inputs += ["-ss", f"{float(music.get('start', 0)):.3f}", "-i", bed]
        graph.append(f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={music.get('gain_db', 0)}dB,"
                     f"{sc.audio_fit(total, fps)}[bed]")
        if music.get("duck", True):
            graph += ["[voice]asplit[voice][key]",
                      "[bed][key]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400[bed]"]
        graph.append("[voice][bed]amix=inputs=2:normalize=0:duration=first[mix]")
    else:
        graph.append("[voice]anull[mix]")
    target = f"I={lufs}:TP=-2:LRA=11"
    first = run(["ffmpeg", "-hide_banner", "-nostats", *inputs, "-filter_complex",
                 ";".join(graph) + f";[mix]loudnorm={target}:print_format=json[o]", "-map", "[o]", "-f", "null", "-"])
    m = loudnorm_json(first.stderr)
    if m["input_i"] in ("-inf", "inf"):
        norm = ""
        print("the mix is silent, loudness left as is")
    else:
        norm = (f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
                f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:"
                f"linear=true,")
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
         ";".join(graph) + f";[mix]{norm}{sc.audio_fit(total, fps)}[o]", "-map", "[o]",
         "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scripts", default=os.environ.get("SHOWREEL_SCRIPTS"))
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--mix", help="use this mix instead of making one")
    a = ap.parse_args()
    if not a.scripts:
        sys.exit("give --scripts <S> (resolve-showreel-tools/scripts) or set SHOWREEL_SCRIPTS")
    sys.path.insert(0, str(Path(a.scripts).resolve()))
    import segcache as sc
    import footage
    import subs

    doc = json.loads((HERE / "edl.json").read_text(encoding="utf-8"))
    edl = doc if isinstance(doc, dict) else {"segments": doc}
    segs = edl["segments"]
    ids = [s["id"] for s in segs]
    if len(set(ids)) != len(ids):
        sys.exit("segment ids repeat: " + ", ".join(sorted({i for i in ids if ids.count(i) > 1})))
    fps = edl.get("fps", 30)
    full = tuple(edl.get("size", (1920, 1080)))
    scale = 0.5 if a.preview else 1.0
    size = tuple(int(v * scale) // 2 * 2 for v in full)
    build = HERE / "build" / ("preview" if a.preview else "final")
    venc = sc.VENC_PREVIEW if a.preview else sc.VENC_FINAL
    subs_path = HERE / "subtitles.json"
    cues = json.loads(subs_path.read_text(encoding="utf-8")) if subs_path.exists() else []
    unknown = sorted({c["seg"] for c in cues} - set(ids))
    if unknown:
        sys.exit("subtitles name segments that are not in edl.json: " + ", ".join(unknown))

    started = time.monotonic()
    pngs, drawn = sc.subtitle_pngs([(c["text"], f"{c.get('style', 'sub')}@{full[0]}x{full[1]}") for c in cues],
                                   subs.render, HERE / "build" / "subs_png", code_files=[HERE / "subs.py"])
    items = load_items()
    jobs, counts = [], []
    for seg in segs:
        job, frames, to_local_t = segment_job(seg, items, fps, size, sc, footage)
        mine = [(png, x, y, to_local_t(c["t0"]), to_local_t(c["t1"])) for c, (png, x, y) in zip(cues, pngs) if c["seg"] == seg["id"]]
        job["video"] = sc.overlay_subs(job["inputs"], job["graph"], job["video"], mine, 0.0, fps, scale)
        jobs.append(job)
        counts.append(frames)
    done = sc.encode_segments(jobs, build, venc)
    rebuilt = [j["name"] for j, (_, fresh) in zip(jobs, done) if fresh]
    cat = sc.concat_copy([p for p, _ in done], build / "cat.mov")
    if a.mix:
        mixed = Path(a.mix).resolve()
    else:
        mixed = mix(cat, edl, segs, counts, fps, a.lufs, build / "mix.wav" if a.preview else ROOT / "audio" / "mix.wav", sc)
    watch = sc.mux(cat, mixed, build / "edit.mp4")
    print(f"다시 만든 구간 {len(rebuilt)}/{len(jobs)}: {', '.join(rebuilt) or '없음'} · 자막 그림 {drawn}장 · "
          f"{sum(counts)}프레임 {sum(counts) / fps:.2f}초 · {time.monotonic() - started:.1f}초 걸림")
    for p in (cat, mixed, watch):
        print(f"  {p}")


if __name__ == "__main__":
    main()
