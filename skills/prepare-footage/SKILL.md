---
name: prepare-footage
description: "촬영본·사진·생성 클립을 목록(manifest)으로 정리하고, HDR·HEIC·회전을 바로잡은 사본과 재료 시트, 말 받아쓰기를 만드는 기술. 생성 클립을 프로젝트 규격으로 맞출 때도 쓴다."
disable-model-invocation: true
---

# 편집 재료 정리

Read ../resolve-showreel-tools/SKILL.md

입력은 사용자 재료의 위치(폴더·파일, 사용자가 나눈 분류), 프로젝트 폴더, adapter가 확인한 `S`다. 결과는 `footage/manifest.json`, `footage/norm/`의 정규화 사본, `qa/sheet_footage*.png`, 말 갈래면 `stt/`의 받아쓰기와 판정, 그리고 재료에서 찾은 문제(HDR, 풀레인지, 회전, 촬영일 없음, 읽기 실패)의 목록이다. 무엇을 쓰고 어떤 순서로 놓을지는 edit-footage가 정한다. 다음 단계는 이 skill을 부른 playbook이 정한다. 파일 계약은 `../resolve-showreel-tools/references/contract.md`의 "편집 프로젝트 파일"에 있다.

## 직접 불러도 지킬 것

- 사용자 원본은 읽기만 한다. 고치거나 옮기거나 지우지 않는다. 사본은 `footage/norm/`에만 만든다.
- 개인 사진·영상을 외부 서비스로 올리지 않는다. 유료 받아쓰기(Scribe)는 음성 길이와 파일 수를 알리고 승인받은 뒤에만 쓴다.
- 원본이 프로젝트 밖에 있으면 manifest에 원래 경로가 남는다. 원본이 지워지면 `footage/norm/` 사본이 정본이 된다는 점을 제작노트에 적는다. 정규화가 "원본 그대로"인 재료는 원본이 지워지면 다시 쓸 수 없으니, 사용자가 원본을 정리하겠다고 하면 그 재료를 프로젝트 안으로 복사할지 먼저 묻는다.
- 모든 작업 파일은 프로젝트 폴더 안에 둔다.

## 재료 목록

사용자가 폴더로 나눠 준 분류(예: 가족, 친구, 신혼여행)는 폴더마다 `--tag`로 붙인다. 분류는 사용자가 정한 구성의 단서라 버리지 않는다.

```bash
python3 $S/footage.py probe <재료 폴더·파일…> --out <프로젝트>/footage/manifest.json [--tag <분류>]
python3 $S/footage.py probe <프로젝트>/gen/outputs --source generated --out <프로젝트>/footage/manifest.json
```

출력 끝의 요약 줄을 읽는다. 종료 코드가 0이어도 다음 항목은 처리할 일이다.

| 항목 | 뜻 | 처리 |
| --- | --- | --- |
| HDR | iPhone 촬영본(HLG, HEVC 10bit). ffmpeg로 그냥 풀면 색이 바랜다 | 아래 "정규화" |
| 풀레인지 | `yuvj420p`·`pc`. 이대로 한 구간을 만들어 이으면 스트림 설정이 중간에 바뀐다 | 구간 렌더 필터 끝을 `segcache.SDR_TAIL`로 맺는다(edit-footage). 범위와 색 행렬을 실제로 바꾼다 |
| 회전 | 영상의 표시 회전, 사진의 EXIF 방향. 크기는 회전을 반영한 값이다 | 영상은 ffmpeg가 풀 때 적용한다. 사진은 정규화 |
| 촬영일 없음 | 메신저로 받았거나 편집된 파일 | 사용자 분류와 파일 이름 순서로 둔다. 날짜 순서가 중요하면 사용자에게 묻는다 |
| 읽기 실패 | 손상된 파일, ffprobe·Pillow가 못 읽는 파일 | 목록을 사용자에게 보인다. 정규화와 재료 시트는 이 항목을 건너뛴다 |
| 건너뜀 | 지원하지 않는 형식(움직이는 GIF, `.AAE` 같은 부속 파일) | 이름 목록을 보고 재료가 빠졌으면 사용자에게 다른 형식으로 받는다 |

촬영일은 시간대를 붙여 적는다. JPEG·TIFF는 EXIF의 시간대 태그(OffsetTimeOriginal)를 쓰고, 그 태그가 없는 시각만 이 컴퓨터의 시간대로 본다. manifest는 그 순간 순서로 정렬한다. 재료 id는 프로젝트의 모든 manifest(`footage/*.json`)에서 대소문자를 가리지 않고 겹치지 않게 붙는다. 해외에서 찍은 사진의 순서가 영상과 어긋나면 사용자에게 묻는다.

## 정규화

```bash
python3 $S/footage.py normalize <프로젝트>/footage/manifest.json --out <프로젝트>/footage/norm [--size 1920x1080]
```

- HDR 영상은 SDR 사본으로 만든다. macOS는 `avconvert`, 다른 OS는 ffmpeg `zscale` 톤매핑이다. 톤매핑 결과의 색은 재료 시트로 원본 썸네일과 비교해 본다.
- HEIC는 회전을 적용한 JPG로, EXIF 방향이 있는 JPG는 똑바로 세운 사본으로 만든다. `sips -s format jpeg`는 회전을 적용하지 않아 쓰지 않는다.
- 그 밖의 재료는 원본을 그대로 쓴다(`norm`이 원본 경로).
- 원본보다 새 사본이 이미 있으면 다시 만들지 않는다. 사본을 다시 쓰면 그 재료를 쓰는 구간 캐시가 모두 무효가 되기 때문이다. 원본을 바꿨거나 설정을 바꿔 다시 만들려면 `--force`를 준다. 사본은 숨은 임시 파일에 쓴 뒤 이름을 바꾼다.
- 생성 클립 맞춤(`conform`)의 사본은 `--force`여도 건드리지 않는다. 원본이 더 새것이면 그렇다고 알리니 `conform`을 다시 돌린다.
- HDR 사본 크기는 `--size`의 긴 변에 맞춘다. 세로 촬영본은 세로로 둔다.

## 재료 시트

```bash
python3 $S/footage.py sheet <프로젝트>/footage/manifest.json --out <프로젝트>/qa/sheet_footage.png
```

시트를 Read로 열어 본다. 재료마다 가운데 프레임과 id·분류·길이·크기·날짜·HDR·회전·생성 표시가 있다. 다음을 확인하고 결과에 적는다.

- 옆으로 누운 사진·영상이 없는가. 있으면 그 재료의 회전 값을 확인한다.
- 같은 장면을 여러 번 찍은 것(연속 촬영, 다시 찍기)이 어느 것인가. 편집에서 하나만 고르도록 표시한다.
- 흔들림·초점·노출이 나쁜 재료, 얼굴이 가려진 재료.

## 받아쓰기

말 갈래(사람이 말하는 촬영본, 녹화 강의, 인터뷰)에서 한다. 경로는 adapter의 "받아쓰기 경로"를 따른다(로컬 엔진 먼저, 나쁘면 승인 후 Scribe).

- 받아쓴 파일은 `stt/<id>.stt.json`(Scribe는 `stt/<id>.eleven.stt.json`)이다. `words`의 단어 시각이 점프컷과 자막 시각의 정본이 된다.
- 원고나 대본이 있으면 대조용으로 넘긴다(`--expect-file`). 철자 힌트로 넘기지 않는다.
- 노래·웃음·효과음 구간은 엉뚱한 말로 적힌다. 그 구간은 자막을 직접 쓴다고 표시한다.
- 고유명사(사람 이름, 교회·회사 이름)는 사용자가 준 표기로 고칠 목록을 만든다.

## 생성 클립 맞춤

generate-clips가 받아 온 클립은 프로젝트 규격과 다르다(Flow는 1280×720 24fps에 효과음이 들어 있었다). 편집에 넣기 전에 한 번에 맞춘다.

```bash
python3 $S/footage.py conform <프로젝트>/gen/outputs/*.mp4 --out <프로젝트>/footage/norm --size 1920x1080 --fps 30 --manifest <프로젝트>/footage/manifest.json
```

시작 시각을 0으로 두고(`setpts`, 이음의 1프레임 빈틈을 막는다), lanczos로 키우고, fps를 맞추고, 소리를 버린다. 사본 이름은 manifest id라 다른 폴더의 같은 파일 이름이 서로 덮어쓰지 않는다. `--manifest` 없이 이름이 같은 클립을 주면 멈추고, 사본이 원본 자리에 쓰일 때도 멈춘다. HDR 클립은 먼저 SDR로 톤매핑한다(`to_sdr`). 화소 비율이 1이 아닌 클립은 정사각 화소로 편다. 색 행렬 태그가 없는 HD 클립은 BT.709로 읽는다(`segcache.sdr_head`). 출력의 프레임 수가 길이 × fps와 맞는지 본다.

## 자주 생기는 문제

| 증상 | 조치 |
| --- | --- |
| 아이폰 영상 색이 바래 보임 | HDR이다. 정규화로 SDR 사본을 만들고 사본을 쓴다 |
| 이어 붙인 영상이 중간에 멈추거나 길이가 틀림 | 풀레인지 재료가 섞였다. 그 구간 필터 끝을 `segcache.SDR_TAIL`로 맺고 다시 만든다. `segcache.concat_copy`가 잇기 전에 막는다 |
| 맞춤 사본이나 구간의 색 태그가 bt709가 아님 | ffmpeg 8.1은 `-color_trc` 같은 인코더 옵션보다 프레임 태그를 따른다. 필터 끝의 `setparams`로 적는다. `footage.py conform`은 그렇게 한다. HDR은 이 태그 변경으로 고쳐지지 않으니 정규화부터 한다 |
| 사진이 옆으로 누움 | HEIC를 `sips`로 바꿨거나 EXIF를 무시했다. `footage.py normalize`로 다시 만든다 |
| 받아쓰기가 구간을 통째로 빠뜨림 | 원고를 철자 힌트로 줬다. 힌트 없이 다시 받아쓰고 원고는 대조로만 쓴다 |

## references

| 파일 | 언제 읽나 |
| --- | --- |
| `references/footage.md` | 재료 형식별 사실(HDR, 풀레인지, HEIC 회전, 촬영일 출처, 생성 클립 규격)과 확인한 사례 |
