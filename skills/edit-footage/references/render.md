# 구간 렌더

`$S/segcache.py`를 프로젝트의 `edit/render.py`에서 불러 쓴다. 같은 편집을 여러 번 고쳐 보는 일이 대부분이라 고친 부분만 다시 만드는 구조를 처음부터 쓴다.

## 구조

1. 구간마다 한 번, 납품 화질(x264 slow crf17)로 인코딩하면서 그 구간의 자막을 같이 입힌다.
2. 모든 구간을 같은 인코더 설정으로 만들어 stream copy로 잇는다(concat demuxer, `-c copy`). `concat_copy`는 잇기 전에 구간마다 코덱·크기·pix_fmt·색 범위·fps·timebase·오디오 형식을 비교하고, 다르면 다른 항목을 적고 멈춘다.
3. 믹스는 이어 붙인 영상에 `-c:v copy`로 얹는다.

전체 길이를 다시 압축하는 단계가 없다. 구간 파일 이름은 그 구간 ffmpeg 작업 전체의 해시다. 해시에는 입력 파일과 그 크기·수정 시각, 필터, 프레임 수, 인코더가 들어간다. 바뀌지 않은 구간은 그대로 쓰고, 이전 판으로 되돌릴 때도 다시 만들지 않는다(구간마다 최근 3판을 보관한다). 자막 그림은 (그림 코드, 스타일, 문장) 해시로 저장해 바뀐 줄만 다시 그린다. 그림 그리기와 구간 인코딩은 병렬로 돌린다. 잇기 전 검사는 다 만든 파일만 읽으므로 구간 해시를 바꾸지 않는다.

## 쓰는 법

```python
import sys
from pathlib import Path
sys.path.insert(0, "<S>")            # adapter 가 확인한 scripts 절대 경로
import segcache as sc

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
FPS = 30

def main():
    pngs, drawn = sc.subtitle_pngs([(c["text"], c["style"]) for c in SUBS], subs.render, BUILD / "subs_png",
                                   code_files=[HERE / "subs.py"], workers=6)
    sc.build_if_changed(TITLE_SRC, [HERE / "title.py"], [sys.executable, HERE / "title.py"])
    jobs = []
    for i, seg in enumerate(EDL):
        job = segment_job(i, seg)    # {name, inputs, graph -> [vo][ac], frames, video, audio}
        job["video"] = sc.overlay_subs(job["inputs"], job["graph"], "vo", cues_in(seg), start[i], FPS)
        jobs.append(job)
    done = sc.encode_segments(jobs, BUILD / "final", sc.VENC_FINAL)   # 미리보기: VENC_PREVIEW, 절반 크기
    print("다시 만든 구간:", [j["name"] for j, (_, rebuilt) in zip(jobs, done) if rebuilt])
    cat = sc.concat_copy([p for p, _ in done], BUILD / "final/cat.mov")
    # cat.mov 의 대사 소리와 효과음·음악으로 믹스를 만든 뒤
    sc.mux(cat, BUILD / "mix.wav", BUILD / "final/edit.mp4")

if __name__ == "__main__":           # 자막 그림을 새 프로세스로 그린다. 이 줄이 없으면 macOS 에서 멈춘다
    main()
```

렌더 스크립트의 실행 부분은 `if __name__ == "__main__":` 아래에 둔다. `subtitle_pngs`는 그림을 별도 프로세스에서 그리는데, macOS의 프로세스는 렌더 스크립트를 처음부터 다시 읽는다. 보호가 없으면 각 프로세스가 렌더를 다시 시작하려다 `BrokenProcessPool`로 끝난다(편집 fixture에서 재현). 그림 함수(`subs.render`)도 같은 이유로 렌더 스크립트가 아닌 별도 모듈의 최상위 함수여야 한다.

`segment_job`은 프로젝트가 쓴다. 한 구간의 필터는 다음 순서를 기본으로 한다.

```text
[0:v]trim=start=<in>:end=<out>,setpts=PTS-STARTPTS,fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,
     pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,<sc.SDR_TAIL>[vo]
[0:a]atrim=start=<in>:end=<out>,asetpts=PTS-STARTPTS,aresample=48000[ac]
```

`sc.SDR_TAIL`은 `scale=out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709`다. 앞의 `scale`은 범위와 색 행렬을 실제로 바꾸고, `setparams`는 transfer와 primaries 태그만 적는다. ffmpeg 8.1은 `VENC`의 `-color_trc` 같은 인코더 옵션보다 프레임 태그를 따라서, 이것이 없으면 JPEG 사진 구간은 태그가 비고 Flow 클립 구간은 sRGB로 남아 잇기 전 검사가 멈췄다(2026-12-15 편집 fixture). 태그만 바꾸므로 HDR 재료는 prepare-footage에서 먼저 SDR로 바꾼다.

점프컷이 있는 구간은 남길 조각마다 `trim`을 만들어 `concat`하고, 소리 조각 끝마다 12ms `afade`를 준다. 사진 구간은 `-loop 1 -framerate 30 -t <길이> -i <사진>`으로 넣는다.

마감(`finish.py`)과 납품 사본(`share_copy.py`)은 deliver-video가 `edit.mp4`나 `cat.mov`와 `mix.wav`로 한다.

## 잰 시간

2026-12 릴레이 영상: 2분 1초, 구간 16개, 자막 35줄, M2 Pro. 기존 방식은 구간마다 중간 파일(crf14)을 만든 뒤 자막을 얹으며 전체를 한 번 더 압축했다.

| 상황 | 기존 | 구간 렌더 |
| --- | --- | --- |
| 처음부터 전체 | 186초 | 87초(구간 62초, 타이틀 15초, 자막 그림 6초) |
| 자막 한 줄 수정 | 85초 | 13초(그림 1장, 구간 1개) |
| 수정한 줄 되돌리기 | 85초 | 4초 |
| 소리만 수정 | 85초 | 4초 |
| 한 장면 길이 수정 | 92초 | 8초 |
| 자막 그림 코드 수정(전부 다시 그림) | 85초 | 57초 |
| 미리보기(절반 크기) 처음 | 27초 | 12초 |
| 미리보기에서 한 줄 수정 | 27초 | 5초 |

압축을 한 번만 하므로 화질도 나빠지지 않았다. 무손실 기준과 비교해 PSNR 43.5→45.2dB, SSIM 0.992→0.993. 소리는 기존 납품본과 바이트 단위로 같았다.

2026-12 축가 B안(프레임마다 Python으로 그림, 3분 34초, 55구간): 미리보기 960×540 처음 55.2초, 최종 1080p 640초(10분 51초). 최종이 미리보기의 약 11.6배였다. 프레임 그리기가 병목인 판은 그림 크기에 비례하는 것보다 더 늘 수 있으니, 미리보기 시간과 이 배수로 예상 시간을 알린다.

## 지킬 것

- 모든 구간은 같은 `VENC`로 만든다. 타이틀 카드처럼 다른 스크립트가 만든 영상도 한 구간으로 다시 인코딩한다.
- 모든 구간 그림 필터에 `fps=`를 넣고 끝을 `sc.SDR_TAIL`로 맺는다. 휴대폰 재료에는 풀레인지와 가변 fps가, 사진과 생성 클립에는 다른 색 태그가 섞인다.
- 자막 PNG 입력은 `-loop 1 -t <화면에 있는 시간>`으로 넣는다(`overlay_subs`가 한다). `-t` 없이 루프시키면 35줄에 8분, 넣으면 10초였다.
- 자막 시각은 프레임 격자(1/fps)에 맞춘다(`overlay_subs`가 한다).
- 동시 인코딩은 2개가 기본이다. 10코어에서 1개 76초, 2개 69초, 3·4개 71초였다.
- 미리보기에 하드웨어 인코더(`h264_videotoolbox`)를 써도 빨라지지 않았다(11.1초 대 11.3초, 파일 5배). 최종본에는 쓰지 않는다.
- 소리만 바꿨으면 구간을 다시 만들지 않는다. 믹스와 `mux`만 다시 한다.
- 시간을 비교할 때는 다른 렌더가 돌고 있는지 먼저 본다(`uptime`, `ps`). 겹치면 1.5배 넘게 느려졌다.
- `segcache.py`의 `VENC_*`, `COLOR`, 해시 규칙을 바꾸면 모든 프로젝트의 구간 캐시가 무효가 된다. 바꿀 때는 다시 렌더할 프로젝트와 그 시간을 먼저 적는다.

## 색 행렬

타이틀 카드의 마지막 프레임을 첫 장면 첫 프레임과 맞출 때처럼, Python으로 그린 RGB와 영상 프레임을 오갈 때는 색 변환 행렬을 명시한다.

- 디코드: `scale=in_color_matrix=bt709:in_range=tv:out_range=pc`
- 인코드: `scale=in_range=pc:out_color_matrix=bt709:out_range=tv`

## 렌더 캐시 정리

구간 캐시는 2분 영상에서 약 400MB, 축가 B안(`edit/B/build/`)에서 2.8GB였다. `cleanup.py`는 이것을 "후속 작업용"으로 보여 준다. 다시 렌더할 계획(예: 나중에 받을 영상 편지를 넣기)이 있으면 남기라고 보고에 적는다.
