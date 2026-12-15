# 재료 형식별 사실

`footage.py`가 다루는 재료의 성질과 확인한 사례다. 도구의 명령은 이 skill의 `SKILL.md`, 파일 계약은 adapter의 `contract.md` "편집 프로젝트 파일"에 있다.

## 영상

| 성질 | 알아보는 법 | 문제 | 확인한 사례 |
| --- | --- | --- | --- |
| HDR(HLG) | `transfer`가 `arib-std-b67`, HEVC 10bit(`yuv420p10le`) | ffmpeg로 그냥 풀면 색이 바랜다 | 2026-12 릴레이 영상의 아이폰 촬영본이 HLG였다. 편집에 쓴 10개를 `avconvert -p Preset1920x1080`으로 SDR 사본으로 만들어 썼고, 원본이 지워진 뒤에는 이 사본이 정본이 됐다 |
| HDR(PQ) | `transfer`가 `smpte2084` | 같다 | 사례 없음. 같은 경로로 처리하고 시트로 색을 본다 |
| 풀레인지 | `pix_fmt`이 `yuvj420p`, `color_range`가 `pc` | 이 재료로 만든 구간을 stream copy로 이으면 스트림 설정이 중간에 바뀌어 필터 그래프가 다시 초기화되고 프레임 번호가 처음부터 다시 센다 | 2026-12 축가 재료 23개 중 3개(화면 녹화, 타임랩스 등). 모든 구간 필터에 `scale=out_range=tv`를 넣어 해결했다 |
| 색 태그 | JPEG 사진은 transfer·primaries가 비어 있고, Flow 클립은 transfer가 sRGB(`iec61966-2-1`)다 | ffmpeg 8.1은 인코더 옵션 `-color_trc bt709`보다 프레임의 태그를 따른다. 구간마다 태그가 달라 잇기 전 검사가 멈춘다 | 2026-12-15 편집 fixture. 필터 끝에서 `setparams`로 bt709를 적어 해결했다(`segcache.SDR_TAIL`) |
| 색 행렬 태그 없음 | `color_space`가 비었거나 `unknown`인 영상(manifest의 `color_space`) | ffmpeg는 BT.601로 읽어 `SDR_TAIL`에서 BT.709로 바꾼다. HD 영상이면 색이 조금 달라진다 | 2026-12-15 합성 720p 클립. 태그만 붙인 같은 비트스트림과 프레임 해시가 달랐고, 필터 맨 앞에 `segcache.sdr_head`를 두면 같았다 |
| 표시 회전 | ffprobe `stream_side_data` `rotation`(−90이면 270) | 크기를 그대로 읽으면 세로 영상을 가로로 배치한다 | 축가 재료 23개 중 8개. ffmpeg는 풀 때 회전을 적용하므로 크기만 바꿔 읽는다 |
| 가변 fps | `fps`가 29.97·29.99처럼 소수 | 구간 프레임 수가 어긋난다 | 휴대폰 촬영본 대부분. 구간 필터의 `fps=<프로젝트 fps>`로 고정한다 |
| 촬영일 | `com.apple.quicktime.creationdate`(현지 시각대 포함), 없으면 `creation_time`(UTC) | UTC 값을 현지 날짜로 읽으면 하루가 어긋날 수 있다. 시간대가 다른 문자열을 글자 순으로 정렬하면 순서가 틀린다 | 아이폰 영상은 앞의 것이 있었다. `footage.py`는 시간대를 붙여 적고 그 순간 순서로 정렬한다 |
| 소리 | 44.1kHz·48kHz, 모노·스테레오가 섞인다 | 구간마다 다르면 잇기가 깨진다 | 구간 오디오를 `pcm_s16le 48000 2ch`로 통일한다(`segcache.AENC_SEG`) |

## 사진

| 성질 | 알아보는 법 | 문제 | 확인한 사례 |
| --- | --- | --- | --- |
| HEIC 회전 | HEIF `irot`·EXIF 방향 | `sips -s format jpeg`는 회전을 적용하지 않는다 | 축가 사진 145장. ImageIO 썸네일 API(회전 적용)로 바꾼 `heic2jpg.js`를 썼다 |
| JPG EXIF 방향 | EXIF 0x0112가 1이 아님 | 일부 도구가 무시한다 | Pillow `exif_transpose`로 세운 사본 |
| 촬영일 | JPG는 EXIF DateTimeOriginal, HEIC는 macOS `mdls`의 내용 생성일 | 메신저로 받은 사진에는 없다 | 축가 168개 중 33개가 날짜 없음 |
| 크기 | 메신저로 받은 사진은 720px 안팎 | 화면 전체로 키우면 흐리다 | 작은 사진은 액자·여러 장 배치로 쓴다(edit-footage) |

## 생성 클립

| 성질 | 값(2026-12-13 Flow) | 처리 |
| --- | --- | --- |
| 크기·fps | 1280×720, 24fps, 8.04초 | `footage.py conform`: lanczos 1920×1080, 30fps |
| 시작 시각 | 0이 아닌 경우가 있어 이음에 1프레임 빈틈이 생겼다 | `setpts=PTS-STARTPTS` |
| 소리 | Flow가 효과음을 넣는다(평균 −26~−35dB) | 버린다. 효과음은 prepare-video-audio가 정한다 |
| 전달 특성 | `iec61966-2-1`(sRGB) 태그 | 구간 인코딩이 bt709로 태그한다. 시트로 색을 본다 |
