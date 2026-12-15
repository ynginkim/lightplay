#!/usr/bin/env python3
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "skills/resolve-showreel-tools/scripts"
TEMPLATE = ROOT / "skills/resolve-showreel-tools/assets/edit"
sys.path.insert(0, str(S))
import segcache as sc  # noqa: E402
import footage  # noqa: E402

CAN_TONE_MAP = bool(shutil.which("avconvert") or footage.has_filter("zscale"))


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def frame_hashes(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v", "-f", "framemd5", "-"],
                         capture_output=True, text=True, check=True).stdout
    return [line.rsplit(",", 1)[-1].strip() for line in out.splitlines() if line and not line.startswith("#")]


def stream_durations(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json",
                          str(path)], capture_output=True, text=True, check=True).stdout
    return {s["codec_type"]: float(s["duration"]) for s in json.loads(out)["streams"]}


def loudness(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    tail = err[err.rfind("Summary:"):]
    return (float(re.search(r"I:\s+(-?[\d.]+)", tail).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+)", tail).group(1)))


def luma(path):
    import numpy as np
    w, h = (int(v) for v in subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
         str(path)], capture_output=True, text=True, check=True).stdout.strip().split(","))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, w * h * 3 // 2)[:, :w * h].reshape(-1, h, w)


def samples(path):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "f32le", "-ac", "1",
                          "-ar", "48000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def onset(x, level=0.5):
    import numpy as np
    return int(np.argmax(np.abs(x) > level * np.abs(x).max()))


SLOW_SPEECH = """#!{python}
import os, sys
a = sys.argv[1:]
if any("sidechaincompress" in x for x in a):
    speech = a.index("-i")
    a[speech:speech] = ["-readrate", "1"]
os.execv({real!r}, [{real!r}, *a])
"""


def blank_draw(text, style):
    import numpy as np
    return np.zeros((8, 8, 4), dtype="float32")


def tiny_job(name, src, frames=2, extra=None):
    return {"name": name, "inputs": ["-i", str(src), "-f", "lavfi", "-t", "1", "-i", "anullsrc=r=48000:cl=stereo"],
            "graph": [f"[0:v]scale=64:64,fps=30,{sc.SDR_TAIL}[v]",
                      f"[1:a]{sc.audio_fit(frames, 30)}[a]"],
            "video": "v", "audio": "a", "frames": str(frames), "extra": extra}


class Work(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="lp-footage-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class SegmentTests(Work):
    def test_untagged_hd_clip_keeps_its_pixels(self):
        bare, tagged = self.tmp / "bare.mp4", self.tmp / "tagged.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=0.2", "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv420p", bare)
        ff("-i", bare, "-c", "copy", "-bsf:v", "h264_metadata=matrix_coefficients=1:video_full_range_flag=0:"
           "colour_primaries=1:transfer_characteristics=1", tagged)
        outs = []
        for src, space in ((bare, None), (tagged, "bt709")):
            head = sc.sdr_head(space, 1280, 720)
            job = {"name": src.stem, "inputs": ["-i", str(src), "-f", "lavfi", "-t", "1", "-i", "anullsrc=r=48000:cl=stereo"],
                   "graph": [f"[0:v]{head}scale=1920:1080:flags=lanczos,setsar=1,fps=30,{sc.SDR_TAIL}[v]",
                             f"[1:a]{sc.audio_fit(6, 30)}[a]"], "video": "v", "audio": "a", "frames": "6"}
            outs.append(sc.encode_segment(job, self.tmp / "seg", sc.VENC_PREVIEW)[0])
        self.assertEqual(frame_hashes(outs[0]), frame_hashes(outs[1]), "an untagged HD clip must be read as BT.709")

    def test_join_refuses_audio_that_is_shorter_than_its_frames(self):
        src = self.tmp / "src.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=3", "-f", "lavfi", "-i", "sine=f=440:d=3", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", src)
        segs = []
        for n in range(2):
            job = {"name": f"s{n}", "inputs": ["-ss", "0", "-t", "2.02", "-i", str(src)],
                   "graph": [f"[0:v]fps=30,{sc.SDR_TAIL}[v]",
                             "[0:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,atrim=0:1.984[a]"],
                   "video": "v", "audio": "a", "frames": "60"}
            segs.append(sc.encode_segment(job, self.tmp / "seg", sc.VENC_PREVIEW)[0])
        with self.assertRaises(SystemExit) as caught:
            sc.check_joinable(segs)
        self.assertIn("audio", str(caught.exception))
        fitted = tiny_job("fit", src, frames=61)
        out = sc.encode_segment(fitted, self.tmp / "seg", sc.VENC_PREVIEW)[0]
        d = stream_durations(out)
        self.assertAlmostEqual(d["audio"], d["video"], delta=0.001)

    def test_join_accepts_a_folder_with_an_apostrophe(self):
        folder = self.tmp / "Kim's wedding"
        src = self.tmp / "c.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=64x64:r=30:d=0.2", "-pix_fmt", "yuv420p", src)
        segs = [sc.encode_segment(tiny_job(f"x{n}", src, extra=n), folder, sc.VENC_PREVIEW)[0] for n in range(2)]
        cat = sc.concat_copy(segs, folder / "cat.mov")
        self.assertEqual(len(frame_hashes(cat)), 4)

    def test_join_check_refuses_late_audio(self):
        clips = []
        for i in range(2):
            clip = self.tmp / f"late{i}.mov"
            ff("-f", "lavfi", "-i", "color=c=gray:s=64x64:r=30:d=2", "-itsoffset", "0.2", "-f", "lavfi", "-i",
               "sine=f=300:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", clip)
            clips.append(clip)
        with self.assertRaises(SystemExit):
            sc.check_joinable(clips)

    def test_damaged_subtitle_sidecar_is_redrawn(self):
        sys.path.insert(0, str(TEMPLATE))
        import subs
        cache = self.tmp / "subs"
        (png, x, y), = sc.subtitle_pngs([("안녕", "sub@640x360")], subs.render, cache, workers=1)[0]
        png.with_suffix(".json").write_text("")
        placed, drawn = sc.subtitle_pngs([("안녕", "sub@640x360")], subs.render, cache, workers=1)
        self.assertEqual((drawn, placed[0][1:]), (1, (x, y)))

    def test_pruning_keeps_other_segments_and_the_version_in_use(self):
        src = self.tmp / "c.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=64x64:r=30:d=0.2", "-pix_fmt", "yuv420p", src)
        out = self.tmp / "seg"
        other = sc.encode_segment(tiny_job("a.b", src), out, sc.VENC_PREVIEW)[0]
        first = sc.encode_segment(tiny_job("a", src, extra=1), out, sc.VENC_PREVIEW)[0]
        for v in (2, 3):
            sc.encode_segment(tiny_job("a", src, extra=v), out, sc.VENC_PREVIEW)
        os.utime(first, (1, 1))
        again, rebuilt = sc.encode_segment(tiny_job("a", src, extra=1), out, sc.VENC_PREVIEW)
        self.assertFalse(rebuilt)
        sc.encode_segment(tiny_job("a", src, extra=4), out, sc.VENC_PREVIEW)
        self.assertTrue(other.exists(), "segment a must not prune a.b")
        mine = [f for f in out.iterdir() if re.fullmatch(r"a\.[0-9a-f]{12}\.mov", f.name)]
        self.assertEqual(len(mine), 3, "segment a keeps three versions")
        self.assertTrue(again.exists(), "a cache hit marks that version as recently used")

    def test_blank_subtitle_and_stray_cue_fail_with_a_message(self):
        with self.assertRaises(SystemExit):
            sc.subtitle_pngs([("   ", "sub")], blank_draw, self.tmp / "subs")
        with self.assertRaises(SystemExit):
            sc.overlay_subs([], [], "v0", [(self.tmp / "x.png", 0, 0, 1.0, 2.0)], 5.0, 30)


class FootageTests(Work):
    def footage(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(S / "footage.py"), *map(str, args)], capture_output=True, text=True,
                              cwd=cwd or self.tmp)

    def test_normalize_twice_changes_nothing_and_keeps_conformed_clips(self):
        from PIL import Image
        media = self.tmp / "media"
        media.mkdir()
        exif = Image.Exif()
        exif[0x0112] = 6
        Image.new("RGB", (64, 32), (200, 40, 40)).save(media / "turned.jpg", exif=exif)
        ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=24:d=0.5", "-pix_fmt", "yuv420p", media / "gen.mp4")
        man = self.tmp / "footage/manifest.json"
        self.assertEqual(self.footage("probe", media / "turned.jpg", "--out", man).returncode, 0)
        self.assertEqual(self.footage("probe", media / "gen.mp4", "--source", "generated", "--out", man).returncode, 0)
        r = self.footage("conform", media / "gen.mp4", "--out", self.tmp / "footage/norm", "--size", "640x360",
                         "--fps", "30", "--manifest", man)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.footage("normalize", man, "--out", self.tmp / "footage/norm").returncode, 0)
        items = {x["id"]: x for x in json.loads(man.read_text())["items"]}
        stamp = Path(items["turned"]["norm"]).stat().st_mtime_ns
        self.assertEqual(self.footage("normalize", man, "--out", self.tmp / "footage/norm").returncode, 0)
        items = {x["id"]: x for x in json.loads(man.read_text())["items"]}
        self.assertEqual(Path(items["turned"]["norm"]).stat().st_mtime_ns, stamp, "a finished copy is not rewritten")
        self.assertTrue(items["gen"]["norm_by"].startswith("conform"), "normalize keeps the conformed copy")
        with Image.open(items["turned"]["norm"]) as im:
            self.assertEqual(im.size, (32, 64), "the copy is turned upright")
        probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height,r_frame_rate", "-of", "csv=p=0", items["gen"]["norm"]],
                               capture_output=True, text=True).stdout.strip()
        self.assertEqual(probe, "640,360,30/1")
        self.assertEqual(self.footage("normalize", man, "--out", self.tmp / "footage/norm", "--force").returncode, 0)
        self.assertEqual(self.footage("probe", media / "gen.mp4", "--source", "generated", "--out", man).returncode, 0)
        items = {x["id"]: x for x in json.loads(man.read_text())["items"]}
        self.assertTrue(items["gen"]["norm_by"].startswith("conform"), "--force and a new probe keep the conformed copy")

    def test_conform_temp_names_never_hit_another_copy(self):
        gen = self.tmp / "gen"
        gen.mkdir()
        for name, color in (("talk.part.mp4", "red"), ("talk.mp4", "blue")):
            ff("-f", "lavfi", "-i", f"color=c={color}:s=320x180:r=30:d=0.3", "-pix_fmt", "yuv420p", gen / name)
        man = self.tmp / "footage/gen.json"
        r = self.footage("conform", gen / "talk.part.mp4", gen / "talk.mp4", "--out", self.tmp / "footage/norm",
                         "--size", "320x180", "--manifest", man)
        self.assertEqual(r.returncode, 0, r.stderr)
        norms = [Path(x["norm"]) for x in json.loads(man.read_text())["items"]]
        self.assertEqual(len(set(norms)), 2)
        self.assertTrue(all(n.exists() for n in norms), norms)

    def test_ids_are_unique_across_the_project_and_case(self):
        from PIL import Image
        for folder in ("a", "b"):
            (self.tmp / folder).mkdir()
        Image.new("RGB", (32, 32), "red").save(self.tmp / "a/IMG_001.jpg")
        Image.new("RGB", (32, 32), "blue").save(self.tmp / "b/img_001.jpg")
        self.footage("probe", self.tmp / "a/IMG_001.jpg", "--out", self.tmp / "footage/manifest.json")
        self.footage("probe", self.tmp / "b/img_001.jpg", "--out", self.tmp / "footage/gen.json")
        ids = [x["id"].casefold() for m in ("manifest", "gen")
               for x in json.loads((self.tmp / f"footage/{m}.json").read_text())["items"]]
        self.assertEqual(len(set(ids)), 2, ids)
        clash = self.tmp / "footage/clash.json"
        clash.write_text(json.dumps({"items": [{"id": "Img_001", "path": "x.jpg", "kind": "image"}]}))
        with self.assertRaises(SystemExit):
            footage.manifest_items(sorted((self.tmp / "footage").glob("*.json")))

    @unittest.skipUnless(CAN_TONE_MAP, "no HDR to SDR tool here")
    def test_conform_tone_maps_hdr_and_unsqueezes_pixels(self):
        gen = self.tmp / "gen"
        gen.mkdir()
        ff("-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=0.3,"
           "setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc", "-c:v", "libx265",
           "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1", "-x265-params", "log-level=error", gen / "hlg.mp4")
        ff("-f", "lavfi", "-i", "color=c=white:s=720x480:r=30:d=0.3,setsar=32/27", "-pix_fmt", "yuv420p", gen / "dv.mp4")
        r = self.footage("conform", gen / "hlg.mp4", gen / "dv.mp4", "--out", self.tmp / "norm", "--size", "640x360")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("HDR", r.stdout)
        self.assertGreater(luma(self.tmp / "norm/dv.mov")[0, 180, 4], 200, "anamorphic clip fills 16:9")

    def test_jpeg_time_zone_tag_is_used(self):
        from PIL import Image
        exif = Image.Exif()
        ifd = exif.get_ifd(0x8769)
        ifd[0x9003], ifd[0x9011] = "2024:07:26 10:00:00", "-07:00"
        Image.new("RGB", (16, 16)).save(self.tmp / "trip.jpg", exif=exif)
        self.assertEqual(footage.image_date(self.tmp / "trip.jpg")[0], "2024-07-26T10:00:00-07:00")

    def test_storyboard_uses_edl_fps_and_the_kept_picture(self):
        from PIL import Image
        import numpy as np
        proj = self.tmp / "proj"
        (proj / "media").mkdir(parents=True)
        ff("-f", "lavfi", "-i", "color=c=red:s=320x180:r=24:d=1", "-f", "lavfi", "-i",
           "color=c=blue:s=320x180:r=24:d=2", "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]",
           "-pix_fmt", "yuv420p", proj / "media/rb.mp4")
        (proj / "edit").mkdir()
        (proj / "edit/edl.json").write_text(json.dumps({"fps": 24, "segments": [
            {"id": "s1", "kind": "shot", "src": "media/rb.mp4", "in": 0, "out": 2, "keep": [[1, 2]]},
            {"id": "s2", "kind": "shot", "src": "media/rb.mp4", "in": 1.5, "out": 2.5, "frames": 48}]}))
        r = self.footage("storyboard", proj / "edit/edl.json", "--out", proj / "qa/storyboard.png")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("합계 3.00초", r.stdout)
        px = np.asarray(Image.open(proj / "qa/storyboard.png").convert("RGB")).reshape(-1, 3).astype(int)
        red = ((px[:, 0] > 180) & (px[:, 1] < 60) & (px[:, 2] < 60)).sum()
        self.assertEqual(red, 0, "no thumbnail from material the jump cut removed")

    def test_broken_image_and_unsupported_file_are_reported(self):
        media = self.tmp / "media"
        media.mkdir()
        (media / "broken.jpg").write_bytes(b"")
        (media / "clip.3gp").write_bytes(b"\0" * 16)
        (media / "moving.gif").write_bytes(b"GIF89a")
        man = self.tmp / "manifest.json"
        r = self.footage("probe", media, "--out", man)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("clip.3gp", r.stdout)
        self.assertIn("moving.gif", r.stdout)
        items = json.loads(man.read_text())["items"]
        self.assertEqual(len(items), 2)
        self.assertTrue(all(x.get("error") for x in items))
        self.assertEqual(self.footage("normalize", man, "--out", self.tmp / "norm").returncode, 0)

    def test_hdr_preset_follows_the_long_edge(self):
        self.assertEqual(footage.avconvert_preset((1080, 1920)), "Preset1920x1080")
        self.assertEqual(footage.avconvert_preset((1280, 720)), "Preset1280x720")
        self.assertEqual(footage.avconvert_preset((2560, 1440)), "Preset3840x2160")

    def test_conform_names_copies_by_manifest_id(self):
        clips = []
        for folder in ("a", "b"):
            (self.tmp / folder).mkdir()
            clips.append(self.tmp / folder / "01-box.mp4")
            ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=24:d=0.3", "-pix_fmt", "yuv420p", clips[-1])
        man = self.tmp / "manifest.json"
        r = self.footage("conform", *clips, "--out", self.tmp / "norm", "--size", "320x180", "--fps", "30", "--manifest", man)
        self.assertEqual(r.returncode, 0, r.stderr)
        norms = {x["norm"] for x in json.loads(man.read_text())["items"]}
        self.assertEqual(len(norms), 2)
        self.assertTrue(all(Path(n).exists() for n in norms))
        umask = os.umask(0)
        os.umask(umask)
        for f in [man, *map(Path, norms)]:
            self.assertEqual(f.stat().st_mode & 0o777, 0o666 & ~umask, f"{f.name} gets the usual file permissions")

    def test_items_sort_by_instant_across_time_zones(self):
        data = {"items": [{"id": "utc09", "date": "2024-07-26T09:00:00+00:00"},
                          {"id": "kst10", "date": "2024-07-26T10:00:00+09:00"}]}
        footage.save(self.tmp / "m.json", data)
        self.assertEqual([x["id"] for x in data["items"]], ["kst10", "utc09"])
        self.assertIsNotNone(footage.datetime.fromisoformat(footage.parse_date("2024:07:26 12:00:00")).tzinfo)

    def test_storyboard_reads_sources_from_the_project(self):
        edl = self.tmp / "proj/edit/edl.json"
        self.assertEqual(footage.resolve_src(edl, "media/a.mp4"), (self.tmp / "proj/media/a.mp4").resolve())


class TranscriptionTests(Work):
    def test_scribe_gets_only_the_sound_of_a_video(self):
        import eleven
        clip = self.tmp / "phone.mov"
        ff("-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=1", "-f", "lavfi", "-i", "sine=f=300:d=1",
           "-metadata", "location=+37.5665+126.9780/", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", clip)
        sent = eleven.sound_only(clip, self.tmp)
        probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format_tags",
                                           "-of", "json", str(sent)], capture_output=True, text=True).stdout)
        self.assertEqual([s["codec_type"] for s in probe["streams"]], ["audio"])
        self.assertNotIn("location", json.dumps(probe))
        wav = self.tmp / "voice.wav"
        ff("-f", "lavfi", "-i", "sine=f=300:d=1", wav)
        self.assertEqual(eleven.sound_only(wav, self.tmp), wav)

    def test_stt_result_folder_exists_before_the_paid_call(self):
        import eleven
        seen = {}
        real = eleven.stt
        eleven.stt = lambda path, lang: seen.setdefault("dir", (self.tmp / "proj/stt").is_dir()) and {"text": ""}
        try:
            eleven.cmd_stt(type("A", (), {"file": "x.wav", "lang": "kor", "json": str(self.tmp / "proj/stt/x.eleven.stt.json")}))
        finally:
            eleven.stt = real
        self.assertTrue(seen["dir"])


class DeliveryTests(Work):
    def master(self, amplitude):
        path = self.tmp / "m.mp4"
        ff("-f", "lavfi", "-i", "color=c=gray:s=640x360:r=30:d=4", "-f", "lavfi", "-i",
           f"aevalsrc={amplitude}*sin(2*PI*997*t)|{amplitude}*sin(2*PI*997*t):s=48000:d=4", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k", path)
        return path

    def test_edit_mode_report_does_not_ask_for_motion_graphics(self):
        r = subprocess.run([sys.executable, str(S / "qa_check.py"), str(self.master(0.2)), "--edit", "--qa",
                            str(self.tmp / "qa")], capture_output=True, text=True)
        report = (self.tmp / "qa/qa_report.md").read_text()
        self.assertIn("확인할 것", report, r.stderr)
        self.assertNotIn("새 사건", report)

    def test_share_copy_keeps_true_peak_under_minus_one(self):
        r = subprocess.run([sys.executable, str(S / "share_copy.py"), str(self.master(0.995)), "--profile", "kakao"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLessEqual(loudness(self.tmp / "m_카톡용.mp4")[1], -1.0)

    def test_share_copy_deletes_only_its_own_pass_logs(self):
        for decoy in (".film.passport.jpg", ".film.password.txt"):
            (self.tmp / decoy).write_text("keep")
        r = subprocess.run([sys.executable, str(S / "share_copy.py"), str(self.master(0.2)), "--profile", "kakao",
                            "--out", str(self.tmp / "film.mp4")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.tmp / ".film.passport.jpg").exists() and (self.tmp / ".film.password.txt").exists())
        self.assertEqual(sorted(f.name for f in self.tmp.iterdir() if ".pass" in f.name and "film" in f.name),
                         [".film.passport.jpg", ".film.password.txt"])

    def test_share_copy_levels_match_the_stream(self):
        src = self.tmp / "m60.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=60:d=0.5", "-f", "lavfi", "-i", "sine=f=300:d=0.5",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", src)
        for profile, out, want in (("kakao", "k.mp4", "1920,1080,41,30/1"), ("screen", "s.mp4", "1920,1080,42,60/1")):
            r = subprocess.run([sys.executable, str(S / "share_copy.py"), str(src), "--profile", profile,
                                "--out", str(self.tmp / out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                  "stream=width,height,r_frame_rate,level", "-of", "csv=p=0", str(self.tmp / out)],
                                 capture_output=True, text=True).stdout.strip()
            self.assertEqual(got, want, profile)

    @unittest.skipUnless(CAN_TONE_MAP, "no HDR to SDR tool here")
    def test_share_copy_tone_maps_an_hdr_master(self):
        src = self.tmp / "hlg.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=0.5,"
           "setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc", "-f", "lavfi", "-i",
           "sine=f=300:d=0.5", "-c:v", "libx265", "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1",
           "-x265-params", "log-level=error", "-c:a", "aac", src)
        r = subprocess.run([sys.executable, str(S / "share_copy.py"), str(src), "--profile", "kakao",
                            "--out", str(self.tmp / "sdr.mp4")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("HDR", r.stdout, "the row says the picture was tone-mapped")

    def test_finish_keeps_the_loudness_window_after_a_peak_cut(self):
        hot = self.tmp / "hot.mp4"
        ff("-f", "lavfi", "-i", "color=c=gray:s=640x360:r=30:d=4", "-f", "lavfi", "-i",
           "anoisesrc=a=0.95:c=white:d=4,aformat=channel_layouts=stereo", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-c:a", "pcm_s16le", hot)
        wav = self.tmp / "hot.wav"
        ff("-i", hot, "-vn", "-c:a", "pcm_s16le", wav)
        target = round(loudness(wav)[0], 1)
        r = subprocess.run([sys.executable, str(S / "finish.py"), "--video", str(hot), "--audio", str(wav),
                            "--name", "hot", "--outdir", str(self.tmp / "out"), "--lufs", str(target)],
                           capture_output=True, text=True)
        row = next(line for line in r.stdout.splitlines() if "hot_공유용.mp4" in line and "LUFS" in line)
        share = loudness(self.tmp / "out/hot_공유용.mp4")[0]
        if abs(share - target) > 1:
            self.assertIn("음량", row, f"{share} LUFS against {target} is flagged")
        self.assertIn("낮춤", row, "the peak cut is shown")

    def test_qa_check_reports_a_silent_edit(self):
        quiet = self.tmp / "quiet.mp4"
        ff("-f", "lavfi", "-i", "color=c=gray:s=640x360:r=30:d=2", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
           "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", quiet)
        r = subprocess.run([sys.executable, str(S / "qa_check.py"), str(quiet), "--edit", "--qa", str(self.tmp / "qa")],
                           capture_output=True, text=True)
        self.assertIn("무음", (self.tmp / "qa/qa_report.md").read_text(), r.stderr)


class TemplateTest(Work):
    def test_edit_template_renders_joins_and_mixes(self):
        p = self.tmp / "proj"
        (p / "media").mkdir(parents=True)
        (p / "audio").mkdir()
        ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=4", "-f", "lavfi", "-i", "sine=f=300:d=4",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", p / "media/talk.mp4")
        ff("-f", "lavfi", "-i", "testsrc2=s=800x600:d=1", "-frames:v", "1", p / "media/photo.jpg")
        ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=24:d=3", "-pix_fmt", "yuv420p", p / "media/gen.mp4")
        ff("-f", "lavfi", "-i", "sine=f=220:d=10", "-ac", "2", p / "audio/bgm.wav")
        probe = [sys.executable, str(S / "footage.py"), "probe"]
        subprocess.run(probe + [str(p / "media/talk.mp4"), str(p / "media/photo.jpg"), "--out",
                                str(p / "footage/manifest.json")], check=True, capture_output=True)
        subprocess.run(probe + [str(p / "media/gen.mp4"), "--source", "generated", "--out",
                                str(p / "footage/gen.json")], check=True, capture_output=True)
        shutil.copytree(TEMPLATE, p / "edit")
        (p / "edit/edl.json").write_text(json.dumps({"fps": 30, "size": [640, 360], "music": {"file": "audio/bgm.wav"},
                                                    "segments": [
            {"id": "s1", "kind": "shot", "src": "talk", "in": 0.0, "out": 3.0, "keep": [[0.0, 1.013], [1.7, 3.0]]},
            {"id": "s2", "kind": "photo", "src": "photo", "in": 0, "out": 1.5},
            {"id": "s3", "kind": "generated", "src": "gen", "in": 0, "out": 2.0}]}))
        (p / "edit/subtitles.json").write_text(json.dumps([
            {"seg": "s1", "t0": 0.2, "t1": 1.0, "text": "hello", "style": "sub"},
            {"seg": "s1", "t0": 2.0, "t1": 2.8, "text": "world", "style": "sub"}]))
        cmd = [sys.executable, str(p / "edit/render.py"), "--scripts", str(S), "--lufs", "-16"]
        first = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertRegex(first.stdout, r"믹스 -1[56]\.\d LUFS", "the render reports the mix it made")
        srt = (p / "edit/build/final/edit.srt").read_text(encoding="utf-8")
        self.assertIn("00:00:00,200 --> 00:00:01,000\nhello", srt)
        self.assertIn("00:00:01,300 --> 00:00:02,100\nworld", srt, "cue times follow the jump cut")
        frames = round(1.013 * 30) + round(1.3 * 30) + 45 + 60
        cat = p / "edit/build/final/cat.mov"
        self.assertEqual(len(frame_hashes(cat)), frames)
        d = stream_durations(cat)
        self.assertAlmostEqual(d["audio"], frames / 30, delta=0.001)
        self.assertAlmostEqual(stream_durations(p / "audio/mix.wav")["audio"], frames / 30, delta=0.001)
        self.assertAlmostEqual(loudness(p / "audio/mix.wav")[0], -16, delta=0.5)
        again = subprocess.run(cmd, capture_output=True, text=True)
        self.assertIn("다시 만든 구간 0/3", again.stdout, again.stderr)
        given = p / "audio/given.wav"
        ff("-f", "lavfi", "-i", "sine=f=500:d=20", "-ac", "2", given)
        stamp = (p / "audio/mix.wav").stat().st_mtime_ns
        muxed = subprocess.run(cmd + ["--mix", str(given)], capture_output=True, text=True)
        self.assertEqual(muxed.returncode, 0, muxed.stderr)
        self.assertEqual((p / "audio/mix.wav").stat().st_mtime_ns, stamp, "--mix leaves audio/mix.wav alone")
        self.assertAlmostEqual(stream_durations(p / "edit/build/final/edit.mp4")["audio"], frames / 30, delta=0.03)
        (p / "edit/subtitles.json").unlink()
        bare = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(bare.returncode, 0, bare.stderr)
        self.assertFalse((p / "edit/build/final/edit.srt").exists(), "no stale subtitle file after the lines go")


class TemplateTimingTests(Work):
    def project(self, name, edl, cues=None):
        p = self.tmp / name
        (p / "media").mkdir(parents=True, exist_ok=True)
        (p / "audio").mkdir(exist_ok=True)
        shutil.copytree(TEMPLATE, p / "edit")
        (p / "edit/edl.json").write_text(json.dumps(edl))
        if cues:
            (p / "edit/subtitles.json").write_text(json.dumps(cues))
        return p

    def render(self, p, *extra, env=None):
        return subprocess.run([sys.executable, str(p / "edit/render.py"), "--scripts", str(S), *extra],
                              capture_output=True, text=True, env=env)

    def test_jump_cuts_land_on_planned_frames_at_any_source_rate(self):
        starts = [k * 0.6667 for k in range(10)]
        for rate, fr in (("25", 25.0), ("30000/1001", 30000 / 1001)):
            with self.subTest(rate=rate):
                p = self.project(f"p{int(fr)}", {"fps": 30, "size": [320, 180], "segments": [
                    {"id": "s1", "kind": "shot", "src": "media/count.mp4", "in": 0, "out": 7,
                     "keep": [[a, a + 17 / 30] for a in starts]}]})
                ff("-f", "lavfi", "-i", f"color=c=black:s=320x180:r={rate}:d=7,geq=lum='16+N':cb=128:cr=128",
                   "-f", "lavfi", "-i", "sine=f=300:d=7", "-c:v", "libx264", "-crf", "0", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-shortest", p / "media/count.mp4")
                r = self.render(p)
                self.assertEqual(r.returncode, 0, r.stderr)
                cat = p / "edit/build/final/cat.mov"
                levels = luma(cat)[:, 90, 160].astype(int) - 16
                self.assertEqual(len(levels), 170)
                for k, a in enumerate(starts):
                    self.assertLessEqual(abs(levels[17 * k] - a * fr), 1.5, f"piece {k} starts at its planned frame")
                d = stream_durations(cat)
                self.assertAlmostEqual(d["audio"], d["video"], delta=0.001)

    def test_subtitle_follows_the_jump_cut_and_both_sounds_reach_the_mix(self):
        import numpy as np
        p = self.project("subs", {"fps": 30, "size": [640, 360], "music": {"file": "audio/bgm.wav", "gain_db": -6},
                                  "segments": [{"id": "s1", "kind": "shot", "src": "media/talk.mp4", "in": 0, "out": 1.5,
                                                "keep": [[0, 0.3], [0.5, 1.5]]}]},
                         [{"seg": "s1", "t0": 0.5, "t1": 1.0, "text": "자막", "style": "sub"}])
        ff("-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=2", "-f", "lavfi", "-i", "sine=f=300:d=2",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", p / "media/talk.mp4")
        ff("-f", "lavfi", "-i", "sine=f=220:d=3", "-ac", "2", p / "audio/bgm.wav")
        r = self.render(p)
        self.assertEqual(r.returncode, 0, r.stderr)
        bottom = luma(p / "edit/build/final/cat.mov")[:, 240:, :].max(axis=(1, 2))
        self.assertGreater(bottom[15], 200, "the line is on screen at 0.5 s of the timeline")
        self.assertLess(bottom[3], 200, "not before the cut brings its source time")
        self.assertLess(bottom[33], 200, "gone after its end")
        x = samples(p / "audio/mix.wav")[4800:43200]
        spectrum = abs(np.fft.rfft(x * np.hanning(len(x))))
        hz = np.fft.rfftfreq(len(x), 1 / 48000)
        level = lambda f: spectrum[abs(hz - f) < 3].max() / spectrum.max()
        self.assertGreater(level(300), 0.5, "speech survives the mix")
        self.assertGreater(level(220), 0.01, "music survives under the ducked speech")

    def test_ducked_music_lasts_to_the_end_when_the_speech_arrives_late(self):
        import numpy as np
        p = self.project("slowspeech", {"fps": 30, "size": [320, 180], "music": {"file": "audio/bgm.wav", "gain_db": -6},
                                     "segments": [{"id": "s1", "kind": "shot", "src": "media/talk.mp4", "in": 0, "out": 1.5}]})
        ff("-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=2", "-f", "lavfi", "-i", "sine=f=300:d=2",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", p / "media/talk.mp4")
        ff("-f", "lavfi", "-i", "sine=f=220:d=3", "-ac", "2", p / "audio/bgm.wav")
        shim = self.tmp / "bin/ffmpeg"
        shim.parent.mkdir()
        shim.write_text(SLOW_SPEECH.format(python=sys.executable, real=shutil.which("ffmpeg")))
        shim.chmod(0o755)
        r = self.render(p, env={**os.environ, "PATH": f"{shim.parent}{os.pathsep}{os.environ['PATH']}"})
        self.assertEqual(r.returncode, 0, r.stderr)
        x = samples(p / "audio/mix.wav")[-9600:-1440]
        spectrum = abs(np.fft.rfft(x * np.hanning(len(x))))
        hz = np.fft.rfftfreq(len(x), 1 / 48000)
        level = lambda f: spectrum[abs(hz - f) < 6].max() / spectrum.max()
        self.assertGreater(level(300), 0.5, "speech reaches the end")
        self.assertGreater(level(220), 0.01, "music reaches the end under the ducked speech")

    def test_late_audio_keeps_its_offset_to_the_picture(self):
        p = self.project("late", {"fps": 30, "size": [320, 180], "segments": [
            {"id": "s1", "kind": "shot", "src": "media/late.mov", "in": 0, "out": 2}]})
        ff("-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=3", "-itsoffset", "0.2", "-f", "lavfi", "-i",
           "aevalsrc='if(between(t,0.8,0.85),sin(2*PI*1000*t),0)':s=48000:d=2.8", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", p / "media/late.mov")
        start = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                "stream=start_time", "-of", "csv=p=0", str(p / "media/late.mov")],
                               capture_output=True, text=True).stdout
        self.assertAlmostEqual(float(start), 0.2, delta=0.01, msg="fixture: audio starts 0.2 s after the picture")
        r = self.render(p)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertAlmostEqual(onset(samples(p / "edit/build/final/cat.mov")) / 48000, 1.0, delta=0.005)

    def test_mute_starts_on_the_exact_frame_boundary(self):
        p = self.project("gates", {"fps": 30, "size": [320, 180], "segments": [
            {"id": "s1", "kind": "shot", "src": "media/tone.mp4", "in": 0, "out": 17 / 30},
            {"id": "s2", "kind": "shot", "src": "media/tone.mp4", "in": 0.6, "out": 0.6 + 17 / 30, "mute": True},
            {"id": "s3", "kind": "shot", "src": "media/tone.mp4", "in": 1.2, "out": 1.2 + 17 / 30}]})
        ff("-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=2", "-f", "lavfi", "-i", "sine=f=1000:d=2",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", p / "media/tone.mp4")
        r = self.render(p)
        self.assertEqual(r.returncode, 0, r.stderr)
        x = samples(p / "audio/mix.wav")
        self.assertLess(abs(x[27200:54400]).max(), 1e-4, "the muted segment is silent from its first sample")
        self.assertGreater(abs(x[54400 + 700:54400 + 1600]).max(), 0.05, "the next segment sounds right after its fade-in")

    def test_short_mix_stops_instead_of_cutting_the_picture(self):
        p = self.project("short", {"fps": 30, "size": [320, 180], "segments": [
            {"id": "s1", "kind": "shot", "src": "media/c.mp4", "in": 0, "out": 2}]})
        ff("-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=2", "-pix_fmt", "yuv420p", p / "media/c.mp4")
        ff("-f", "lavfi", "-i", "sine=f=500:d=1", "-ac", "2", p / "audio/short.wav")
        r = self.render(p, "--mix", str(p / "audio/short.wav"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("짧다", r.stderr)

    def test_hdr_original_is_refused(self):
        p = self.project("hdr", {"fps": 30, "size": [320, 180], "segments": [
            {"id": "s1", "kind": "shot", "src": "media/hlg.mp4", "in": 0, "out": 0.5}]})
        ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=0.5,"
           "setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc", "-c:v", "libx265",
           "-pix_fmt", "yuv420p10le", "-x265-params", "log-level=error", p / "media/hlg.mp4")
        r = self.render(p)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("HDR", r.stderr)

    def test_anamorphic_source_fills_the_frame(self):
        p = self.project("sar", {"fps": 30, "size": [640, 360], "segments": [
            {"id": "s1", "kind": "shot", "src": "media/dv.mp4", "in": 0, "out": 1}]})
        ff("-f", "lavfi", "-i", "color=c=white:s=720x480:r=30:d=1,setsar=32/27", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", p / "media/dv.mp4")
        r = self.render(p)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreater(luma(p / "edit/build/final/cat.mov")[0, 180, 4], 200, "no pillarbox at 16:9")

    def test_music_start_places_it_and_offset_skips_into_it(self):
        p = self.project("music", {"fps": 30, "size": [320, 180], "mute": True,
                                   "music": {"file": "audio/beep.wav", "start": 1.0, "offset": 0.5, "duck": False},
                                   "segments": [{"id": "s1", "kind": "shot", "src": "media/c.mp4", "in": 0, "out": 3}]})
        ff("-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=3", "-pix_fmt", "yuv420p", p / "media/c.mp4")
        ff("-f", "lavfi", "-i", "aevalsrc='if(between(t,1.0,1.05),sin(2*PI*800*t),0)':s=48000:d=4", "-ac", "2",
           p / "audio/beep.wav")
        r = self.render(p)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertAlmostEqual(onset(samples(p / "audio/mix.wav")) / 48000, 1.5, delta=0.005)

    def test_long_subtitle_fits_a_vertical_frame(self):
        sys.path.insert(0, str(TEMPLATE))
        import subs
        rgba = subs.render("가나다라마바사아자차카타파하 가나다라마바사아자차", "sub@1080x1920")
        ink = rgba[..., 3].max(axis=0)
        self.assertEqual(ink[0], 0, "left edge is clear")
        self.assertEqual(ink[-1], 0, "right edge is clear")

    def test_subtitle_without_a_korean_font_stops(self):
        sys.path.insert(0, str(TEMPLATE))
        import subs
        from unittest import mock
        with mock.patch("contact_sheet.FONTS", []), self.assertRaisesRegex(RuntimeError, "font"):
            subs.render("가나다", "sub@640x360")


if __name__ == "__main__":
    unittest.main()
