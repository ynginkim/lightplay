# 구간 렌더

`$S/segcache.py`를 프로젝트의 `edit/render.py`에서 불러 쓴다. 같은 편집을 여러 번 고쳐 보는 일이 대부분이라 고친 부분만 다시 만드는 구조를 처음부터 쓴다.

## 구조

1. 구간마다 한 번, 납품 화질(x264 slow crf17)로 인코딩하면서 그 구간의 자막을 같이 입힌다.
2. 모든 구간을 같은 인코더 설정으로 만들어 stream copy로 잇는다(concat demuxer, `-c copy`). `concat_copy`는 잇기 전에 구간마다 코덱·크기·pix_fmt·색 범위·fps·timebase·오디오 형식을 비교하고, 다르면 다른 항목을 적고 멈춘다.
3. 믹스는 이어 붙인 영상에 `-c:v copy`로 얹는다.

전체 길이를 다시 압축하는 단계가 없다. 구간 파일 이름은 그 구간 ffmpeg 작업 전체의 해시다. 해시에는 입력 파일과 그 크기·수정 시각, 필터, 프레임 수, 인코더가 들어간다. 바뀌지 않은 구간은 그대로 쓰고, 이전 판으로 되돌릴 때도 다시 만들지 않는다(구간마다 최근 3판을 보관한다. 다시 쓴 판은 최근 판이 되어 지워지지 않고, 이름이 겹치는 다른 구간의 파일은 건드리지 않는다). 자막 그림은 (그림 코드, 스타일, 문장) 해시로 저장해 바뀐 줄만 다시 그린다. 그림 그리기와 구간 인코딩은 병렬로 돌린다. 잇기 전 검사는 다 만든 파일만 읽으므로 구간 해시를 바꾸지 않는다.

## 쓰는 법

`$S/../assets/edit/`를 프로젝트 `edit/`로 복사한다. `render.py`는 편집 목록을 읽어 구간 작업을 만들고, `subs.py`는 자막을 그린다. 편집 목록의 필드와 기본값은 `render.py` 첫머리에 있다.

```bash
cp -R $S/../assets/edit <프로젝트>/edit
python3 <프로젝트>/edit/render.py --scripts $S --preview         # edit/build/preview/, 절반 크기, VENC_PREVIEW
python3 <프로젝트>/edit/render.py --scripts $S --lufs <목표>      # edit/build/final/cat.mov, audio/mix.wav, edit.mp4
python3 <프로젝트>/edit/render.py --scripts $S --mix <믹스.wav>   # 믹스를 만들지 않고 주어진 믹스를 얹는다
```

결과 첫 줄은 "다시 만든 구간 n/전체", 자막 그림 수, 프레임 수와 걸린 시간이다. 손대지 않고 다시 돌리면 0이어야 한다. 템플릿이 하는 일은 다음과 같다.

1. `footage/*.json`의 manifest를 모두 읽어 `src`(manifest id나 프로젝트 기준 경로)를 정규화 사본이 있으면 그 사본으로 찾는다.
2. 구간마다 파일을 읽어 종류를 정한다. 사진은 `-loop 1`로, 영상은 `keep` 조각마다 `trim`하고 `concat`한다. 소리가 없는 영상과 사진은 무음을 넣는다.
3. 자막 줄의 `t0`·`t1`(원본 기준 초)을 점프컷을 반영한 구간 시각으로 바꿔 `overlay_subs`로 얹는다.
4. 바뀐 구간만 인코딩하고 `concat_copy`로 잇는다.
5. 구간 소리에 `gain_db`·`mute`를 적용하고 `music`을 깔아 덕킹한 뒤 2패스 `loudnorm`으로 `audio/mix.wav`를 만든다. 믹스 길이는 프레임 합 / fps와 샘플 단위로 같다.
6. `mux`로 `edit.mp4`를 만든다. 마감은 `cat.mov`와 `audio/mix.wav`로 deliver-video가 한다.

연출을 더할 때(타이틀 카드, 실사 위 그래픽)는 복사한 `render.py`를 고친다. 렌더 스크립트의 실행 부분은 `if __name__ == "__main__":` 아래에 둔다. `subtitle_pngs`는 그림을 별도 프로세스에서 그리는데, macOS의 프로세스는 렌더 스크립트를 처음부터 다시 읽는다. 보호가 없으면 각 프로세스가 렌더를 다시 시작하려다 `BrokenProcessPool`로 끝난다(편집 fixture에서 재현). 그림 함수(`subs.render`)도 같은 이유로 렌더 스크립트가 아닌 별도 모듈의 최상위 함수여야 한다.

한 구간의 필터는 다음 순서다(템플릿의 `segment_job`).

```text
[0:v]trim=start=<a>:duration=<d>,setpts=PTS-STARTPTS[v0] … concat=n=<조각 수>:v=1:a=1[vc][ac]
[vc]<sc.sdr_head(…)>scale=1920:1080:flags=lanczos:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,
    setsar=1,fps=30,tpad=stop_mode=clone:stop=-1,<sc.SDR_TAIL>[v]
[ac]<sc.audio_fit(frames, 30)>[a]
```

`sc.SDR_TAIL`은 `scale=out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709`다. 앞의 `scale`은 범위와 색 행렬을 실제로 바꾸고, `setparams`는 transfer와 primaries 태그만 적는다. ffmpeg 8.1은 `VENC`의 `-color_trc` 같은 인코더 옵션보다 프레임 태그를 따라서, 이것이 없으면 JPEG 사진 구간은 태그가 비고 Flow 클립 구간은 sRGB로 남아 잇기 전 검사가 멈췄다(2026-12-15 편집 fixture). 태그만 바꾸므로 HDR 재료는 prepare-footage에서 먼저 SDR로 바꾼다.

`sc.sdr_head(color_space, w, h)`는 색 행렬 태그가 없는 HD 영상(긴 변 1280 이상이거나 짧은 변 576 초과)에만 `setparams=colorspace=bt709,`를 돌려준다. ffmpeg는 태그 없는 영상을 BT.601로 읽어 `SDR_TAIL`에서 BT.709로 바꾸므로 색이 조금 달라진다. 같은 720p 비트스트림에 태그만 붙인 파일과 비교하면, 이것을 앞에 둘 때만 프레임 해시가 같았다(framemd5, 2026-12-15). 사진에는 쓰지 않는다. JPEG는 정의상 BT.601이고 ffmpeg도 그렇게 태그한다.

`sc.audio_fit(frames, fps)`는 소리를 정확히 프레임 수 / fps 길이로 자르거나 무음으로 채운다. 구간 소리가 그림보다 짧은 채로 이으면 구간마다 어긋남이 쌓인다(리뷰에서 10구간에 158ms를 쟀다). `check_joinable`은 구간마다 소리와 그림 길이가 1ms 넘게 다르면 멈춘다. `tpad`는 `frames`가 재료보다 길 때 마지막 프레임을 늘인다.

점프컷 조각의 소리 끝마다 12ms `afade`를 준다. 조각 길이는 프레임 단위로 맞춘다(`footage.kept_ranges`). 스토리보드도 같은 함수로 길이를 계산한다.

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
- 모든 구간 그림 필터에 `fps=`를 넣고 끝을 `sc.SDR_TAIL`로 맺는다. 휴대폰 재료에는 풀레인지와 가변 fps가, 사진과 생성 클립에는 다른 색 태그가 섞인다. 태그 없는 HD 영상은 맨 앞에 `sc.sdr_head(...)`를 둔다.
- 모든 구간 소리 끝을 `sc.audio_fit(frames, fps)`로 맺는다.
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

구간 캐시는 2분 영상에서 약 400MB, 축가 B안(`edit/B/build/`)에서 2.8GB였다. `cleanup.py`는 `edit/` 아래 모든 `build/`를 "후속 작업용"으로 보여 주고, 그 안의 `mix*.wav`(스템 제외)는 남긴다. 다시 렌더할 계획(예: 나중에 받을 영상 편지를 넣기)이 있으면 남기라고 보고에 적는다.
