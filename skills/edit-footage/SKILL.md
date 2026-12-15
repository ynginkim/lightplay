---
name: edit-footage
description: "정리된 촬영본·사진·생성 클립으로 편집 목록(EDL)과 자막·타이틀을 만들고, 구간마다 한 번만 인코딩해 이어 붙이는 구간 렌더로 미리보기와 최종 영상을 만드는 기술. 점프컷, 음악 박에 맞춘 몽타주, 자막 번인, 편집 영상 수정에 쓴다."
disable-model-invocation: true
---

# 편집과 구간 렌더

Read ../resolve-showreel-tools/SKILL.md

입력은 `footage/manifest.json`과 정규화 사본, 시간축(말 갈래는 `stt/`의 단어 시각, 음악 갈래는 음원 박 분석과 사용자가 준 가사·구간 타이밍), 구성 의도(사용자가 고른 장면·순서, `storyboard.md`가 있으면 그것), 생성 클립, adapter가 확인한 `S`다. 결과는 `edit/edl.json`, `edit/subtitles.json`, 프로젝트 렌더 스크립트 `edit/render.py`, 스토리보드 시트, `edit/build/`의 구간 캐시와 미리보기·최종 영상(소리는 편집 믹스), 바뀐 구간 목록과 렌더 시간이다. 비평은 critique-video, 마감과 납품 사본은 deliver-video가 한다. 다음 단계는 이 skill을 부른 playbook이 정한다. 파일 계약은 `../resolve-showreel-tools/references/contract.md`의 "편집 프로젝트 파일"에 있다.

## 직접 불러도 지킬 것

- 한 영상의 모든 구간은 같은 인코더 설정, 같은 fps·timebase로 만들고 그림 필터 끝을 `segcache.SDR_TAIL`(limited range, bt709 행렬과 태그)로 맺는다. 색 행렬 태그가 없는 HD 영상은 그림 필터 맨 앞에 `segcache.sdr_head(...)`를 둔다. 구간 소리 끝은 `segcache.audio_fit(frames, fps)`로 맺어 그림과 길이를 맞춘다. 잇기는 `segcache.concat_copy`로 하고 잇기 전 검사를 끄지 않는다.
- 렌더 스크립트의 실행 부분은 `if __name__ == "__main__":` 아래에 둔다. 자막 그림을 별도 프로세스로 그려서, 없으면 macOS에서 `BrokenProcessPool`로 끝난다.
- 자막·카드 시각은 프레임 격자(1/fps)에 맞춘다. 자막은 한 구간 안에만 둔다.
- 최종 렌더 전에 예상 시간(미리보기 시간 × 측정 배수, `references/render.md`)을 사용자에게 알린다. 미리보기와 최종이 10배 넘게 차이 날 수 있다.
- 사용자가 고른 재료와 순서는 그대로 따른다. 빈 자리를 Claude가 채웠으면 근거와 함께 보고한다.
- 실존 인물의 얼굴·말을 지우거나 바꾸는 편집(말 중간을 잘라 뜻을 바꾸기, 생성으로 입모양 바꾸기)을 하지 않는다. 점프컷은 쉼만 줄인다.
- 사용자 원본은 읽기만 하고, 모든 작업 파일은 프로젝트 폴더 안에 둔다.

## 편집 목록

`edit/edl.json`에 구간을 순서대로 적는다. 형식은 계약의 "편집 프로젝트 파일"이다. 구간 종류는 `shot`(촬영본), `photo`, `generated`, `card`(코드로 그린 타이틀·카드)다. 기준은 `references/edit.md`에 있다.

- **말 갈래**: 받아쓰기 단어 시각으로 쉼을 줄인다. 0.6초 넘는 쉼만 약 0.26초로 줄이고, 생각하는 틈(0.45~0.5초)과 동작 중 침묵은 남긴다. 잘린 곳의 소리는 12ms 페이드로 잇는다.
- **음악 갈래**: 가사·구간마다 칸을 나누고 칸 경계를 박 격자에 붙인다. 칸마다 사용자 분류에 맞는 재료를 배정한다. 사용자가 선호를 말했으면(예: 사진보다 영상 먼저, 교복 사진은 다섯 장까지) 그 규칙을 `edl.json`의 `rules`에 문장 목록으로 적는다. JSON에는 주석이 없다. 스토리보드가 `rules`를 함께 보여 준다.
- **생성 칸**: 생성할 장면은 `kind: generated`, `src` 없이 길이·시작 이미지·앞 장면과 이어질 조건을 `note`에 적어 둔다. 채우는 일은 generate-clips가 한다.

편집 목록을 만들면 스토리보드 시트로 순서와 구성을 본다.

```bash
python3 $S/footage.py storyboard <프로젝트>/edit/edl.json --out <프로젝트>/qa/storyboard.png   # footage/*.json 을 모두 읽고 fps 는 edl.json 을 따른다
```

시트를 Read로 열어 보고 사용자에게 보낸다. 같은 재료가 겹치는지, 분류가 몰리는지, 세로 재료가 연달아 오는지 본다. 구간 길이는 렌더와 같은 규칙(`frames`, 없으면 `keep` 조각의 프레임 합, 사진은 `out - in`)으로 계산한다. 출력에 "없는 파일"이 있으면 그 `src`를 고친다.

## 자막과 카드

- `edit/subtitles.json`의 줄은 `{seg, t0, t1, text, style}`이고 시각은 그 구간 원본 기준 초다. 편집 뒤 시각은 점프컷을 반영해 렌더 스크립트가 계산한다.
- 말 갈래 자막은 받아쓴 말을 쓰고, 고유명사는 사용자 표기로 고친다. 한 줄은 첫 단어 0.05초 전에 뜨고, 다음 줄과의 틈이 0.5초 미만이면 다음 줄 직전까지, 아니면 마지막 단어 뒤 0.3초까지 둔다.
- 음악 갈래 자막은 사용자가 준 가사 줄과 타이밍을 정본으로 쓴다. 칸 경계에서 줄이 겹치지 않게 한다.
- 자막 그림은 프로젝트의 그림 모듈(예: `edit/subs.py`)에 `render(text, style)` 함수 하나로 그린다. Pillow로 출력 크기의 RGBA를 그리고, 하단을 살짝 어둡게 하거나 외곽선을 줘 밝은 화면에서도 읽히게 한다.
- 타이틀·카드는 프레임을 그리는 스크립트에 `--still <초>`와 `--sheet` 모드를 먼저 만들어 그림으로 확인하고, 영상은 마지막에 만든다. 연출을 크게 하는 판이면 plan-video의 "콘셉트"를 먼저 하고 **principle-concept-before-template**를 적용한다.

## 구간 렌더

렌더 템플릿 `$S/../assets/edit/`(`render.py`, `subs.py`)를 프로젝트의 `edit/`로 복사해 시작한다. 템플릿이 `segcache.py`를 불러 쓰고, 촬영본(점프컷)·사진·생성 클립·카드 구간, 자막, 믹스를 처리한다. 프로젝트마다 다른 연출은 복사한 파일을 고쳐 더한다. 구조와 측정, 지킬 것은 `references/render.md`에 있다.

```bash
mkdir -p <프로젝트>/edit && cp -R $S/../assets/edit/. <프로젝트>/edit/   # edit/edl.json 이 있어도 edit/ 안으로 복사한다
python3 <프로젝트>/edit/render.py --scripts $S --preview             # 미리보기: 절반 크기, edit/build/preview/
python3 <프로젝트>/edit/render.py --scripts $S --lufs <목표>          # 최종: edit/build/final/cat.mov, audio/mix.wav
```

1. 구간마다 한 번, 납품 화질로 인코딩하면서 그 구간의 자막을 같이 입힌다.
2. 같은 설정의 구간들을 stream copy로 잇는다. `concat_copy`가 잇기 전에 스트림 설정을 비교하고 다르면 멈춘다.
3. 믹스를 이어 붙인 영상에 `-c:v copy`로 얹는다.

구간 파일 이름은 그 구간 작업 전체의 해시라, 바뀌지 않은 구간은 다시 만들지 않고 이전 판으로 되돌릴 때도 비용이 없다. 렌더가 끝나면 다시 만든 구간 목록과 걸린 시간을 결과에 적는다. 예상과 다른 구간이 다시 만들어졌으면 그 구간의 입력·필터를 확인한다.

미리보기는 `VENC_PREVIEW`와 절반 크기로 만든다. 사용자 확인을 받은 뒤 최종(`VENC_FINAL`, 전체 크기)을 만든다.

## 소리

편집 믹스는 렌더 템플릿이 만들어 `audio/mix.wav`에 쓴다. 이어 붙인 구간 소리에 `edl.json`의 `music`을 깔고, 구간 소리가 있는 곳에서 음악을 덕킹한다.

- 말 갈래: 구간 소리가 중심이다. 배경음악을 깔면 prepare-video-audio의 음악 경로(op55)로 만들고 `music.gain_db`를 낮춰 말보다 작게 둔다. 효과음은 prepare-video-audio의 "효과음"대로 공용 라이브러리에서 먼저 찾고, 템플릿의 `mix()`에 입력을 더해 섞는다.
- 음악 갈래: 음원(MR)이 중심이다. `edl.json` 맨 위에 `"mute": true`를 두고, 영상 소리를 쓰는 칸만 그 구간에 `"mute": false`를 적는다. 음악은 그 칸에서만 덕킹된다.
- 구간의 `gain_db`와 `mute`는 믹스에서만 적용한다. 그래서 소리만 바꾸면 구간을 다시 만들지 않고 믹스와 얹기만 다시 한다.
- 음악이 영상 중간에 들어오면 `music.start`에 그 영상 시각을 적는다. 음원의 전주를 건너뛰려면 `music.offset`에 건너뛸 초를 적는다.
- 음량은 납품 프로필의 목표(상영 −16 LUFS, 온라인 −14 LUFS)를 `--lufs`로 주고 2패스 `loudnorm`(true peak −2 dBTP)으로 맞춘다. 렌더가 출력한 믹스 음량이 목표와 1 LU 넘게 다르면 음악·구간 `gain_db`로 고르게 맞춘 뒤 다시 렌더한다.

## 자주 생기는 문제

| 증상 | 조치 |
| --- | --- |
| 자막 입히기가 몇 분씩 걸림 | 자막 PNG 입력에 `-t`가 빠졌다. `segcache.overlay_subs`를 쓴다 |
| 작은 수정마다 전체를 다시 렌더함 | 구간 캐시를 쓰는 구조인지 본다. 다시 만든 구간 목록이 예상과 다르면 그 구간의 입력·필터를 확인한다 |
| `concat_copy`가 "cannot be joined"로 멈춤 | 출력에 적힌 구간의 그 항목이 다르다. 범위·색 태그면 그림 필터 끝을 `SDR_TAIL`로, fps면 `fps=`, 크기면 `scale·pad`를 그 구간 필터에 넣는다 |
| "audio … != video"로 멈춤 | 그 구간 소리가 그림보다 짧거나 길다. 소리 필터 끝을 `segcache.audio_fit(frames, fps)`로 맺는다. 그대로 이으면 구간마다 어긋남이 쌓인다 |
| 태그 없는 HD 영상 구간만 색이 조금 다름 | ffmpeg가 색 행렬 태그가 없는 영상을 BT.601로 읽었다. 그림 필터 맨 앞에 `segcache.sdr_head(color_space, w, h)`를 둔다(템플릿은 한다) |
| 렌더가 `BrokenProcessPool`로 끝남 | 렌더 스크립트에 `if __name__ == "__main__":` 보호가 없다. 자막 그림 함수가 렌더 스크립트 안에 있어도 같은 일이 난다 |
| 이어 붙인 영상이 멈추거나 길이가 틀림 | 구간마다 인코더 설정이나 fps가 다르다. 모든 구간을 같은 `VENC`·fps로 만들고 프레임 수를 확인한다 |
| 구간 경계에서 자막이 앞 장면에 걸침 | 자막 끝을 그 장면 끝으로 자른다 |
| 첫 장면으로 넘어갈 때 색이 튐 | 타이틀 카드의 디코드·인코드 색 행렬을 명시한다(`references/render.md`) |
| 최종 렌더가 미리보기보다 훨씬 오래 걸림 | 프레임마다 Python으로 그리는 구간이 있다. 예상 시간을 먼저 알리고 백그라운드로 돌린다 |

## references

| 파일 | 언제 읽나 |
| --- | --- |
| `references/edit.md` | 편집 목록 만들기: 점프컷 기준, 음악 칸 나누기와 재료 배정, 자막 시각, 생성 칸, 실사 위 연출 |
| `references/render.md` | 구간 렌더: 템플릿과 `segcache.py` 쓰는 법, 구간 필터, 잰 시간, 지킬 것, 색 행렬, 렌더 캐시 정리 |
