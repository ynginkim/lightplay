#!/usr/bin/env python3
"""편집 재료(촬영본·사진·생성 클립) 정리: 목록, 정규화 사본, 생성 클립 맞춤, 재료 시트.

사용법
  footage.py probe <파일·폴더…> --out <프로젝트>/footage/manifest.json [--source shot|generated] [--tag 분류]
  footage.py normalize <manifest.json> --out <프로젝트>/footage/norm [--size 1920x1080] [--only id,id]
  footage.py conform <클립…> --out <프로젝트>/footage/norm [--size 1920x1080] [--fps 30] [--manifest <manifest.json>]
  footage.py sheet <manifest.json> --out <프로젝트>/qa/sheet_footage.png [--per 24] [--thumb 360]
  footage.py storyboard <edl.json> --manifest <manifest.json> --out <프로젝트>/qa/storyboard.png [--fps 30]

probe     ffprobe 로 종류·길이·크기(회전 반영)·회전·fps·코덱·pix_fmt·색 범위·전달 특성·HDR·소리·촬영일을 읽어
          manifest 에 더한다. 같은 경로는 다시 읽되 tags·norm·note 는 그대로 둔다. 원본은 읽기만 한다.
normalize HDR(HLG·PQ) 영상은 SDR 사본으로(macOS avconvert, 없으면 ffmpeg zscale 톤매핑), HEIC 는 회전을 적용한
          JPG 로(macOS ImageIO), EXIF 회전이 있는 JPG 는 회전을 적용한 사본으로 만든다. 그 밖의 재료는 원본을
          그대로 쓴다(norm = 원본). 원본이 지워지면 norm 사본이 정본이다.
conform   생성 클립을 프로젝트 규격으로 맞춘다: 시작 시각 0, lanczos 크기 변환, fps 변환, 소리 제거, x264 crf 14.
sheet     재료마다 가운데 프레임(사진은 그 사진)을 id·길이·크기·HDR·회전·날짜 라벨과 함께 격자로 만든다.
          만든 PNG 는 Read 로 열어 직접 본다.
storyboard 편집 목록의 구간마다 들어가는 순간(in 뒤 0.2초)의 프레임을 순서·편집 뒤 시각·길이·종류·메모 라벨과
          함께 격자로 만든다. 렌더 전에 구성과 순서를 확인하는 용도다. 빈 칸(생성 예정, src 없음)은 회색 칸으로 둔다.
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIDEO = {".mov", ".mp4", ".m4v", ".mkv", ".webm", ".avi", ".mts"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".tif", ".tiff"}
HDR_TRANSFER = {"arib-std-b67", "smpte2084"}
AVCONVERT_PRESETS = {(1280, 720): "Preset1280x720", (1920, 1080): "Preset1920x1080", (3840, 2160): "Preset3840x2160"}


def run(cmd, check=True):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"실패: {' '.join(map(str, cmd[:8]))} …\n{r.stderr[-1500:]}")
    return r


def size_arg(text):
    m = re.fullmatch(r"(\d+)x(\d+)", text)
    if not m:
        raise argparse.ArgumentTypeError("크기는 1920x1080 형식")
    return int(m.group(1)), int(m.group(2))


def media_files(paths):
    for p in map(Path, paths):
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and not f.name.startswith(".") and f.suffix.lower() in VIDEO | IMAGE:
                    yield f.resolve()
        elif p.is_file() and p.suffix.lower() in VIDEO | IMAGE:
            yield p.resolve()
        elif not p.exists():
            sys.exit(f"없는 경로: {p}")


def fraction(text):
    try:
        num, den = str(text).split("/")
        return round(float(num) / float(den), 3) if float(den) else None
    except (ValueError, ZeroDivisionError):
        return None


def rotation_of(stream):
    for side in stream.get("side_data_list", []) or []:
        if "rotation" in side:
            return int(round(float(side["rotation"]))) % 360
    tag = (stream.get("tags") or {}).get("rotate")
    return int(tag) % 360 if tag else 0


def parse_date(text):
    if not text:
        return None
    text = text.strip().replace("Z", "+00:00")
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z", "%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S %z"):
        try:
            return datetime.strptime(text, fmt).isoformat()
        except ValueError:
            continue
    return text


def image_date(path):
    """EXIF DateTimeOriginal for JPEG·PNG·TIFF; Spotlight content date for HEIC on macOS."""
    if path.suffix.lower() in (".heic", ".heif"):
        if shutil.which("mdls"):
            out = run(["mdls", "-raw", "-name", "kMDItemContentCreationDate", path], check=False).stdout
            if out and out != "(null)":
                return parse_date(out), "mdls"
        return None, None
    try:
        from PIL import Image
        with Image.open(path) as im:
            exif = im.getexif()
            value = exif.get_ifd(0x8769).get(0x9003) or exif.get(0x0132)
            if value:
                return parse_date(value), "exif"
    except Exception:
        pass
    return None, None


def image_size(path):
    if path.suffix.lower() in (".heic", ".heif") and shutil.which("sips"):
        out = run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path], check=False).stdout
        w, h = re.search(r"pixelWidth: (\d+)", out), re.search(r"pixelHeight: (\d+)", out)
        if w and h:
            return int(w.group(1)), int(h.group(1)), 0
    try:
        from PIL import Image, ImageOps
        with Image.open(path) as im:
            orient = im.getexif().get(0x0112, 1)
            w, h = im.size
            if orient in (5, 6, 7, 8):
                w, h = h, w
            return w, h, {3: 180, 6: 90, 8: 270}.get(orient, 0)
    except Exception:
        return None, None, 0


def probe_file(path, source):
    item = {"path": str(path), "kind": "video" if path.suffix.lower() in VIDEO else "image", "source": source}
    if item["kind"] == "image":
        w, h, rot = image_size(path)
        date, how = image_date(path)
        item.update(width=w, height=h, rotation=rot, duration=None, hdr=False, date=date, date_source=how)
        return item
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,codec_name,width,height,pix_fmt,color_range,color_transfer,avg_frame_rate,"
             "r_frame_rate:stream_side_data=rotation:stream_tags=rotate:format=duration:format_tags=creation_time,"
             "com.apple.quicktime.creationdate", "-of", "json", path], check=False)
    if r.returncode:
        item.update(error=r.stderr.strip()[-300:])
        return item
    data = json.loads(r.stdout)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    has_audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))
    rot = rotation_of(v)
    w, h = v.get("width"), v.get("height")
    if rot in (90, 270) and w and h:
        w, h = h, w
    tags = data.get("format", {}).get("tags", {}) or {}
    date = tags.get("com.apple.quicktime.creationdate") or tags.get("creation_time")
    item.update(
        duration=round(float(data["format"]["duration"]), 3) if data.get("format", {}).get("duration") else None,
        width=w, height=h, rotation=rot, fps=fraction(v.get("avg_frame_rate")) or fraction(v.get("r_frame_rate")),
        vcodec=v.get("codec_name"), pix_fmt=v.get("pix_fmt"), color_range=v.get("color_range"),
        transfer=v.get("color_transfer"), hdr=v.get("color_transfer") in HDR_TRANSFER, has_audio=has_audio,
        date=parse_date(date), date_source="quicktime" if date else None)
    return item


def unique_id(path, used):
    base = re.sub(r"[^\w가-힣.-]+", "_", path.stem).strip("_") or "item"
    name, n = base, 2
    while name in used:
        name, n = f"{base}_{n}", n + 1
    return name


def load(manifest):
    p = Path(manifest)
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            sys.exit(f"{p}: items 목록이 있는 manifest 가 아니다")
        return data
    return {"version": 1, "items": []}


def save(manifest, data):
    p = Path(manifest)
    p.parent.mkdir(parents=True, exist_ok=True)
    data["items"].sort(key=lambda x: (x.get("date") or "9999", x["id"]))
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def cmd_probe(a):
    data = load(a.out)
    by_path = {x["path"]: x for x in data["items"]}
    used = {x["id"] for x in data["items"]}
    files = list(media_files(a.inputs))
    for f in files:
        item = probe_file(f, a.source)
        old = by_path.get(str(f))
        if old:
            item["id"] = old["id"]
            for keep in ("tags", "norm", "note"):
                if keep in old:
                    item[keep] = old[keep]
            data["items"][data["items"].index(old)] = item
        else:
            item["id"] = unique_id(f, used)
            used.add(item["id"])
            data["items"].append(item)
        if a.tag:
            item["tags"] = sorted(set(item.get("tags", [])) | {a.tag})
        by_path[str(f)] = item
    save(a.out, data)
    vids = [x for x in data["items"] if x["kind"] == "video"]
    print(f"재료 {len(files)}개를 읽었다. manifest: 영상 {len(vids)}, 사진 {len(data['items']) - len(vids)}")
    print(f"  HDR {sum(1 for x in vids if x.get('hdr'))}, 풀레인지 {sum(1 for x in vids if x.get('color_range') == 'pc')}, "
          f"회전 {sum(1 for x in data['items'] if x.get('rotation'))}, 촬영일 없음 {sum(1 for x in data['items'] if not x.get('date'))}, "
          f"읽기 실패 {sum(1 for x in data['items'] if x.get('error'))}")
    for x in data["items"]:
        if x.get("error"):
            print(f"  ✗ {x['id']}: {x['error']}")


def has_filter(name):
    return f" {name} " in run(["ffmpeg", "-hide_banner", "-filters"], check=False).stdout


def to_sdr(src, dst, size):
    preset = AVCONVERT_PRESETS.get(size)
    if platform.system() == "Darwin" and shutil.which("avconvert") and preset:
        run(["avconvert", "-s", src, "-p", preset, "-o", dst, "--replace"])
        return "avconvert " + preset
    if not has_filter("zscale"):
        sys.exit("HDR 를 SDR 로 바꿀 도구가 없다: macOS avconvert 도, ffmpeg zscale(libzimg) 도 없다")
    w, h = size
    vf = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
          f"zscale=t=bt709:m=bt709:r=tv,format=yuv420p,scale={w}:{h}:force_original_aspect_ratio=decrease")
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, "-c:v", "libx264", "-crf", "14", "-preset", "slow",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k", dst])
    return "ffmpeg zscale tonemap(hable)"


def heic_to_jpg(src, dst, max_px):
    if platform.system() != "Darwin":
        sys.exit("HEIC 변환은 macOS ImageIO 경로만 확인했다. 다른 OS 에서는 libheif 로 회전을 적용해 변환한다(미확인)")
    out = run(["osascript", "-l", "JavaScript", HERE / "heic2jpg.js", src, dst, str(max_px)]).stdout.strip()
    if out != "ok":
        sys.exit(f"HEIC 변환 실패: {src} ({out})")
    return "ImageIO(회전 적용)"


def exif_upright(src, dst):
    from PIL import Image, ImageOps
    with Image.open(src) as im:
        if im.getexif().get(0x0112, 1) == 1:
            return None
        ImageOps.exif_transpose(im).convert("RGB").save(dst, quality=92)
    return "EXIF 회전 적용"


def cmd_normalize(a):
    data = load(a.manifest)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    only = set(a.only.split(",")) if a.only else None
    done = 0
    for x in data["items"]:
        if only and x["id"] not in only or x.get("error"):
            continue
        src = Path(x["path"])
        if not src.exists():
            if x.get("norm") and Path(x["norm"]).exists():
                continue          # 원본이 지워졌어도 사본이 정본으로 남아 있다
            sys.exit(f"원본도 사본도 없다: {x['id']} ({src})")
        how, dst = None, None
        if x["kind"] == "video" and x.get("hdr"):
            dst = out / f"{x['id']}.mov"
            how = to_sdr(src, dst, a.size)
        elif x["kind"] == "image" and src.suffix.lower() in (".heic", ".heif"):
            dst = out / f"{x['id']}.jpg"
            how = heic_to_jpg(src, dst, a.max_px)
        elif x["kind"] == "image" and src.suffix.lower() in (".jpg", ".jpeg", ".tif", ".tiff"):
            dst = out / f"{x['id']}.jpg"
            how = exif_upright(src, dst)
        if how:
            x["norm"], x["norm_by"] = str(dst.resolve()), how
            done += 1
            print(f"  {x['id']}: {how} → {dst}")
        else:
            x["norm"], x["norm_by"] = str(src), "원본 그대로"
    save(a.manifest, data)
    print(f"사본 {done}개를 만들었다. 나머지는 원본을 그대로 쓴다(manifest 의 norm).")


def cmd_conform(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    w, h = a.size
    data = load(a.manifest) if a.manifest else None
    for clip in map(Path, a.clips):
        dst = out / f"{clip.stem}.mov"
        vf = (f"setpts=PTS-STARTPTS,scale={w}:{h}:flags=lanczos:force_original_aspect_ratio=decrease,"
              f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={a.fps},scale=out_range=tv:out_color_matrix=bt709,"
              f"format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", clip, "-vf", vf, "-c:v", "libx264", "-crf", "14", "-preset", "slow",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
        cmd += ["-c:a", "pcm_s16le", "-ar", "48000"] if a.keep_audio else ["-an"]
        run(cmd + [dst])
        frames = run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                      "stream=nb_read_frames", "-of", "csv=p=0", dst]).stdout.strip()
        print(f"  {clip.name} → {dst.name}: {frames}프레임 ({int(frames) / a.fps:.3f}초 @ {a.fps}fps)")
        if data is not None:
            by_path = {x["path"]: x for x in data["items"]}
            item = by_path.get(str(clip.resolve()))
            if item is None:
                item = probe_file(clip.resolve(), "generated")
                item["id"] = unique_id(clip, {x["id"] for x in data["items"]})
                data["items"].append(item)
            item["source"] = "generated"
            item["norm"], item["norm_by"] = str(dst.resolve()), f"conform {w}x{h} {a.fps}fps lanczos, 소리 {'유지' if a.keep_audio else '제거'}"
    if data is not None:
        save(a.manifest, data)


def thumb_of(x, cache, size):
    import io
    from PIL import Image
    src = Path(x.get("norm") or x["path"])
    if not src.exists():
        src = Path(x["path"])
    if not src.exists():
        return None
    if x["kind"] == "video":
        t = (x.get("duration") or 0) / 2
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(src), "-frames:v", "1", "-vf",
                            f"scale={size}:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        return Image.open(io.BytesIO(r.stdout)).convert("RGB") if r.returncode == 0 and r.stdout else None
    if src.suffix.lower() in (".heic", ".heif"):
        cache.mkdir(parents=True, exist_ok=True)
        tmp = cache / f"{x['id']}.jpg"
        if not tmp.exists():
            heic_to_jpg(src, tmp, size * 2)
        src = tmp
    from PIL import ImageOps
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((size, size * 2))
        return im.copy()


def cmd_sheet(a):
    data = load(a.manifest)
    items = [x for x in data["items"] if not x.get("error")]
    if not items:
        sys.exit("시트에 넣을 재료가 없다")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cache = out.parent / f".{out.stem}_thumbs"
    cells = []
    for x in items:
        flags = [k for k, on in (("HDR", x.get("hdr")), (f"회전{x.get('rotation')}", x.get("rotation")),
                                 ("풀레인지", x.get("color_range") == "pc"), ("생성", x.get("source") == "generated")) if on]
        dur = f"{x['duration']:.1f}s " if x.get("duration") else ""
        tags = f" [{','.join(x['tags'])}]" if x.get("tags") else ""
        cells.append((thumb_of(x, cache, a.thumb), f"{x['id']}{tags}",
                      f"{dur}{x.get('width')}x{x.get('height')} {(x.get('date') or '날짜 없음')[:16]} {' '.join(flags)}"))
    written = draw_grid(cells, out, a.cols, a.thumb, a.per)
    print("재료 시트(Read 로 열어 본다):\n" + "\n".join(f"  {p.resolve()}" for p in written))


def edl_segments(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    segs = data.get("segments") if isinstance(data, dict) else data
    if not isinstance(segs, list):
        sys.exit(f"{path}: 구간 목록(list 또는 segments)이 없다")
    return segs


def draw_grid(cells, out, cols, cell_w, per=None):
    """cells: [(PIL image or None, line1, line2)]. Writes one or more pages; returns paths."""
    sys.path.insert(0, str(HERE))
    from contact_sheet import font
    from PIL import Image, ImageDraw
    cell_h = int(cell_w * 9 / 16)
    label_h = max(34, cell_w // 8)
    f = font(max(12, cell_w // 24))
    per = per or cols * 6
    pages = [cells[i:i + per] for i in range(0, len(cells), per)]
    written = []
    for n, page in enumerate(pages, 1):
        rows = (len(page) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell_w, rows * (cell_h + label_h)), (24, 24, 24))
        d = ImageDraw.Draw(sheet)
        for i, (im, line1, line2) in enumerate(page):
            cx, cy = (i % cols) * cell_w, (i // cols) * (cell_h + label_h)
            if im is None:
                d.rectangle([cx + 2, cy + 2, cx + cell_w - 3, cy + cell_h - 3], fill=(70, 70, 70))
            else:
                im.thumbnail((cell_w - 4, cell_h - 4))
                sheet.paste(im, (cx + (cell_w - im.width) // 2, cy + (cell_h - im.height) // 2))
            d.text((cx + 6, cy + cell_h + 2), line1[:52], fill=(235, 235, 235), font=f)
            d.text((cx + 6, cy + cell_h + 2 + label_h // 2), line2[:64], fill=(170, 170, 170), font=f)
        path = out if len(pages) == 1 else out.with_name(f"{out.stem}_{n:02d}{out.suffix}")
        sheet.save(path)
        written.append(path)
    return written


def cmd_storyboard(a):
    import io
    from PIL import Image
    segs = edl_segments(a.edl)
    items = {x["id"]: x for x in load(a.manifest)["items"]} if a.manifest else {}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cache = out.parent / f".{out.stem}_thumbs"
    cells, t = [], 0.0
    for i, seg in enumerate(segs, 1):
        src = seg.get("src")
        item = items.get(src) if src in items else ({"id": Path(src).stem, "path": src,
                                                      "kind": "image" if Path(src).suffix.lower() in IMAGE else "video"}
                                                     if src else None)
        frames = seg.get("frames")
        dur = frames / a.fps if frames else max(0.0, float(seg.get("out", 0)) - float(seg.get("in", 0)))
        im = None
        if item:
            if item["kind"] == "video":
                path = Path(item.get("norm") or item["path"])
                at = float(seg.get("in", 0)) + min(0.2, dur / 2)
                r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at:.3f}", "-i", str(path), "-frames:v", "1",
                                    "-vf", f"scale={a.thumb}:-2", "-f", "image2pipe", "-vcodec", "png", "-"],
                                   capture_output=True)
                im = Image.open(io.BytesIO(r.stdout)).convert("RGB") if r.returncode == 0 and r.stdout else None
            else:
                im = thumb_of(item, cache, a.thumb)
        kind = seg.get("kind", "")
        line1 = f"{i:02d} {seg.get('id', '')} {kind}"
        line2 = f"{t:6.2f}s +{dur:.2f}s {src or '빈 칸'} {seg.get('note', '')}"
        cells.append((im, line1, line2))
        t += dur
    written = draw_grid(cells, out, a.cols, a.thumb)
    print(f"구간 {len(segs)}개, 합계 {t:.2f}초. 스토리보드(Read 로 열어 본다):")
    print("\n".join(f"  {p.resolve()}" for p in written))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("probe")
    p.add_argument("inputs", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--source", choices=["shot", "generated"], default="shot")
    p.add_argument("--tag")
    p.set_defaults(fn=cmd_probe)
    p = sp.add_parser("normalize")
    p.add_argument("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--size", type=size_arg, default=(1920, 1080))
    p.add_argument("--only")
    p.add_argument("--max-px", type=int, default=4096)
    p.set_defaults(fn=cmd_normalize)
    p = sp.add_parser("conform")
    p.add_argument("clips", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--size", type=size_arg, default=(1920, 1080))
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--keep-audio", action="store_true")
    p.add_argument("--manifest")
    p.set_defaults(fn=cmd_conform)
    p = sp.add_parser("sheet")
    p.add_argument("manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--per", type=int, default=24)
    p.add_argument("--cols", type=int, default=4)
    p.add_argument("--thumb", type=int, default=360)
    p.set_defaults(fn=cmd_sheet)
    p = sp.add_parser("storyboard")
    p.add_argument("edl")
    p.add_argument("--manifest")
    p.add_argument("--out", required=True)
    p.add_argument("--fps", type=float, default=30)
    p.add_argument("--cols", type=int, default=5)
    p.add_argument("--thumb", type=int, default=320)
    p.set_defaults(fn=cmd_storyboard)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
