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

    def test_items_sort_by_instant_across_time_zones(self):
        data = {"items": [{"id": "utc09", "date": "2024-07-26T09:00:00+00:00"},
                          {"id": "kst10", "date": "2024-07-26T10:00:00+09:00"}]}
        footage.save(self.tmp / "m.json", data)
        self.assertEqual([x["id"] for x in data["items"]], ["kst10", "utc09"])
        self.assertIsNotNone(footage.datetime.fromisoformat(footage.parse_date("2024:07:26 12:00:00")).tzinfo)

    def test_storyboard_reads_sources_from_the_project(self):
        edl = self.tmp / "proj/edit/edl.json"
        self.assertEqual(footage.resolve_src(edl, "media/a.mp4"), (self.tmp / "proj/media/a.mp4").resolve())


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


if __name__ == "__main__":
    unittest.main()
