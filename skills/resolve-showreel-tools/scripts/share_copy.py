#!/usr/bin/env python3
"""납품 프로필별 사본: 상영용·카톡용(H.264·HEVC). 마스터는 그대로 두고 2패스로 새 파일을 만든다.

사용법
  share_copy.py <마스터.mp4> --profile screen|kakao|kakao-hevc [--audio <믹스.wav>] [--kbps N] [--out <파일>] [--ssim]

프로필(값의 근거는 resolve-showreel-tools references/contract.md 의 "납품 프로필")
  screen      상영(예배당·예식장): H.264 High 4.1, 2패스 12000k, AAC 256k
  kakao       카톡·메신저: H.264 High 4.1, 2패스 1650k(aq-mode 3), AAC 128k. 2분 1080p 에서 1/5, SSIM 0.978
  kakao-hevc  더 작게: HEVC 2패스 780k, hvc1 태그, AAC 96k. 2분 1080p 에서 1/10, SSIM 0.972(아이폰·맥·최신 TV)

--audio 를 주면 소리는 그 원본 믹스에서 한 번만 인코딩한다(마스터의 AAC 를 다시 인코딩하면 피크가 오른다).
--kbps 로 영상 비트레이트를 바꿀 수 있다(긴 영상의 카톡용 등). 끝에 크기·비율·음량·피크를, --ssim 이면 마스터
대비 SSIM 을 표로 보여 준다. 2패스 로그는 출력 파일 옆 .<이름>.pass* 에 두고 끝나면 지운다.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

PROFILES = {
    "screen": {"suffix": "_상영용", "vcodec": "libx264", "kbps": 12000, "abitrate": "256k",
               "extra": ["-profile:v", "high", "-level:v", "4.1", "-preset", "slow"]},
    "kakao": {"suffix": "_카톡용", "vcodec": "libx264", "kbps": 1650, "abitrate": "128k",
              "extra": ["-profile:v", "high", "-level:v", "4.1", "-preset", "slow", "-x264-params", "aq-mode=3"]},
    "kakao-hevc": {"suffix": "_카톡용_hevc", "vcodec": "libx265", "kbps": 780, "abitrate": "96k",
                   "extra": ["-preset", "medium", "-tag:v", "hvc1"]},
}
COLOR = ["-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
         "-color_range", "tv"]


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"실패: {' '.join(map(str, cmd[:8]))} …\n{r.stderr[-1500:]}")
    return r


def duration(path):
    return float(json.loads(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json",
                                 path]).stdout)["format"]["duration"])


def loud(path):
    s = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f",
                        "null", "-"], capture_output=True, text=True).stderr
    s = s[s.rfind("Summary:"):]
    g = lambda k: (re.search(k + r":\s+(-?[\d.]+)", s) or [None, None])[1]
    return g("I"), g("Peak")


def ssim(copy, master):
    s = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(copy), "-i", str(master), "-lavfi",
                        "[0:v][1:v]ssim", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.search(r"All:([\d.]+)", s)
    return m.group(1) if m else "?"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("master")
    ap.add_argument("--profile", choices=sorted(PROFILES), required=True)
    ap.add_argument("--audio")
    ap.add_argument("--kbps", type=int)
    ap.add_argument("--out")
    ap.add_argument("--ssim", action="store_true")
    a = ap.parse_args()
    prof = PROFILES[a.profile]
    master = Path(a.master)
    out = Path(a.out) if a.out else master.with_name(master.stem + prof["suffix"] + ".mp4")
    if out.resolve() == master.resolve():
        sys.exit("출력 파일이 마스터와 같다")
    kbps = a.kbps or prof["kbps"]
    dur = duration(master)
    video = ["-c:v", prof["vcodec"], "-b:v", f"{kbps}k", *prof["extra"], *COLOR]
    log = out.with_name(f".{out.stem}.pass")
    if prof["vcodec"] == "libx265":
        p1 = video + ["-x265-params", f"pass=1:stats={log}.log:log-level=error"]
        p2 = video + ["-x265-params", f"pass=2:stats={log}.log:log-level=error"]
    else:
        p1 = video + ["-pass", "1", "-passlogfile", str(log)]
        p2 = video + ["-pass", "2", "-passlogfile", str(log)]
    run(["ffmpeg", "-v", "error", "-y", "-i", master, *p1, "-an", "-f", "mp4", "/dev/null"])
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", master]
    if a.audio:
        cmd += ["-i", a.audio, "-map", "0:v:0", "-map", "1:a:0"]
    else:
        cmd += ["-map", "0:v:0", "-map", "0:a:0?"]
    cmd += [*p2, "-c:a", "aac", "-b:a", prof["abitrate"], "-ar", "48000", "-t", f"{dur:.3f}", "-movflags",
            "+faststart", out]
    run(cmd)
    for f in out.parent.glob(f".{out.stem}.pass*"):
        f.unlink()
    size, base = out.stat().st_size, master.stat().st_size
    lufs, peak = loud(out)
    ratio = f"마스터의 1/{base / size:.1f}" if size < base else f"마스터보다 {size / base:.1f}배 큼. 마스터가 이미 이 프로필보다 작다"
    row = f"{out.name}: {size / 1e6:.1f}MB ({ratio}), {kbps}k, I {lufs} LUFS, peak {peak} dBFS"
    if a.ssim:
        row += f", SSIM {ssim(out, master)}"
    print(row)
    print(f"  {out.resolve()}")


if __name__ == "__main__":
    main()
