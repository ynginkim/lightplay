import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

RATE = 48000
FIT = f"aresample={RATE},apad,atrim=end_sample={round(39 * RATE / 30)}"
BED = f"[1:a]aresample={RATE},aformat=channel_layouts=stereo,volume=-6dB,adelay=delays=0S:all=1,{FIT}"
DUCK = "sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400"
VARIANTS = {
    "bed": f"{BED}[o]",
    "bed, no adelay": BED.replace("adelay=delays=0S:all=1,", "") + "[o]",
    "ducked bed": f"{BED}[b];[0:a]anull[k];[b][k]{DUCK}[o]",
    "ducked bed, key as dbl": f"{BED}[b];[0:a]aformat=sample_fmts=dbl[k];[b][k]{DUCK}[o]",
    "mix": f"{BED}[b];[0:a]asplit[v][k];[b][k]{DUCK}[d];[v][d]amix=inputs=2:normalize=0:duration=first[o]",
    "mix, no duck": f"{BED}[b];[0:a]anull[v];[v][b]amix=inputs=2:normalize=0:duration=first[o]",
    "mix + loudnorm": f"{BED}[b];[0:a]asplit[v][k];[b][k]{DUCK}[d];[v][d]amix=inputs=2:normalize=0:duration=first,"
                      "loudnorm=I=-16:TP=-2:LRA=11[o]",
}


def run(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def amplitude(x, f):
    w = np.hanning(len(x))
    s = abs(np.fft.rfft(x * w)) * 2 / w.sum()
    hz = np.fft.rfftfreq(len(x), 1 / RATE)
    return s[abs(hz - f) < 3].max()


def main():
    print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0])
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        run("-f", "lavfi", "-i", "sine=f=300:d=1.3:sample_rate=48000", "-ac", "2", d / "voice.wav")
        run("-f", "lavfi", "-i", "sine=f=220:d=3", "-ac", "2", d / "bgm.wav")
        for name, graph in VARIANTS.items():
            out = d / "o.f32"
            run("-i", d / "voice.wav", "-i", d / "bgm.wav", "-filter_complex", graph, "-map", "[o]",
                "-f", "f32le", "-ac", "1", "-ar", RATE, out)
            x = np.fromfile(out, "<f4")[4800:43200]
            print(f"{name:26s} 220Hz {amplitude(x, 220):.5f}  300Hz {amplitude(x, 300):.5f}  n={len(x)}")


if __name__ == "__main__":
    sys.exit(main())
