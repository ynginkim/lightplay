# showreel 공유 계약

여러 leaf가 함께 쓰는 기준과 파일 계약이다. 이 파일이 정본이다. 문장은 원본 showreel `SKILL.md`(기준 커밋 `307b3fd`)에서 옮겼고 출처 줄을 절마다 적었다.

## 결과물 기준

원본 `SKILL.md:8-25`.

이 작업은 아래 요청에서 출발했다.

> 당신이 얼마나 놀라운 모션 그래픽 디자이너인지 보여주는 역동적인 한글버전 1분 모션그래픽 비디오를 만들어 보세요. 이력서용 쇼릴 처럼요. 전력을 다해요.

요청의 각 부분이 결과물에 요구하는 것은 다음과 같다.

| 요청 | 뜻 | 결과물에서 확인할 것 |
| --- | --- | --- |
| 당신이 얼마나 놀라운 모션 그래픽 디자이너인지 | 영상 자체가 만든 사람의 실력을 증명한다. 무엇을 말하는지보다 화면을 어떻게 만들었는지가 먼저 보인다 | 화면마다 템플릿으로는 나오지 않는 판단(구도, 움직임 설계, 재질)이 있다 |
| 놀라운 | 보는 사람이 다음 화면을 예상하지 못한다 | 앞 구간과 다른 방식의 화면이 이어서 나온다. 구간마다 "어떻게 만들었지" 싶은 순간이 있다 |
| 역동적인 | 빠르기만 한 영상이 아니다. 빠름과 멈춤, 큼과 작음의 대비가 음악의 박·섹션과 같은 시각에 바뀐다 | 몰아치는 구간과 비운 구간이 모두 있다. 실수로 멈춘 구간이 없고, 멈춤은 의도한 자리에만 있다 |
| 한글버전 | 한글을 번역 자막이 아니라 디자인 재료로 쓴다 | 자모 구조, 획, 네모꼴, 가변 굵기 같은 한글의 형태가 움직임에 쓰인다 |
| 이력서용 쇼릴 | 서로 다른 작업의 가장 좋은 구간을 음악에 맞춰 이어 붙이고 이름(과 연락처)으로 끝나는 형식 | 표현 범위가 넓다(2D·3D·타이포·데이터·사진·생성 그래픽 등). 구간마다 다른 프로젝트처럼 보인다 |
| 전력을 다해요 | 첫 아이디어에서 멈추지 않고 시간과 반복을 아끼지 않는다 | 콘셉트 후보를 여러 개 비교한 기록과 약한 구간을 다시 만든 기록이 있다 |

다른 주제(제품 소개, 행사 홍보, 인물 프로필)에 이 문장이 붙어 오면 주제는 요청대로 따르고, 만드는 기준은 위 표를 따른다. 이 문장이 없는 요청에도 "놀라운·역동적인·한글버전·전력을 다해요" 기준은 그대로 적용한다. "구간마다 다른 프로젝트처럼 보인다"는 기준은 작업 모음 형식(쇼릴)일 때 적용한다. 브랜드·교육 영상처럼 한 작품으로 보여야 하는 영상은 한 영상 안의 일관성을 먼저 지키고, 매체와 움직임으로 장면을 나눈다.

### 편집 영상의 결과물 기준

촬영본·사진·생성 클립이 구성과 시간축을 정하는 영상(`edit-video`)은 위 표 대신 아래 기준을 쓴다. 위 표의 "놀라운", "한글버전" 기준은 타이틀·카드처럼 코드로 만드는 화면에만 적용한다.

| 요구 | 결과물에서 확인할 것 |
| --- | --- |
| 사용자의 재료와 사실을 지킨다 | 사용자가 고른 장면·순서가 그대로다. 인물 이름·관계·날짜·햇수가 사용자가 준 사실과 같다. 실존 인물의 얼굴·목소리·입모양을 생성으로 바꾸지 않았다 |
| 시간축에 맞는다 | 말 갈래는 말을 지우지 않고 쉼만 줄였다. 음악 갈래는 컷이 박 격자와 가사 타이밍에 맞는다 |
| 읽히고 들린다 | 자막이 그 말이 나오는 동안 뜨고 장면을 넘지 않는다. 상영 장소의 화면 크기에서 읽힌다. 말이 배경음에 묻히지 않는다 |
| 이음이 보이지 않는다 | 컷 경계에 빈 프레임·색 튐·소리 튐이 없다. 생성 클립과 촬영본의 이음에서 사물·배치·조명이 이어진다 |

## 기술 기본값

원본 `SKILL.md:33-44`. 요청에 없는 항목은 아래 값으로 진행한다. 사용자가 정한 값과 작업 폴더의 프로젝트 정책이 먼저다.

| 항목 | 기본값 |
| --- | --- |
| 길이·규격 | 60초, 16:9 1920×1080, 30fps. 릴스·쇼츠 용도면 9:16 1080×1920 |
| 나레이션 | 요청에 있거나 내용을 말로 전해야 할 때만 넣는다. 쇼릴은 음악과 화면으로 전한다. 넣을 때는 콘셉트에 맞는 보이스를 `../prepare-video-audio/references/audio.md`의 보이스 표와 `eleven.py voices --lang ko`에서 고른다. Marcus `ibCGc01503OQd2R6i1n1`은 한국어 낭독 설정(`eleven_multilingual_v2`, stability 0.45 · similarity 0.8 · style 0.4)을 검증해 둔 보이스다 |
| 음악 | [op55](https://github.com/ynginkim/op55)가 기본이다. 선택한 ElevenLabs Music은 BYOK로 쓰고, 둘 다 실패하거나 사용 불가하면 내장 합성을 쓴다. 선택 기준은 `../prepare-video-audio/references/music.md` |
| 이미지 | 콘셉트에 필요할 때만 codex-image로 생성한다. 실존 인물의 얼굴은 생성하지 않고 실제 사진만 쓴다 |
| 산출물 | 마스터 MP4, 공유용 MP4, 포스터 JPG, 자막 SRT(나레이션이 있을 때), 제작노트 |
| 음량 | -14 LUFS. `mix.py`가 true peak -2.0 dBTP로 마스터링하고, 검수 기준은 -1.0 dBTP 이하다. 상영 장소에서 트는 영상은 아래 "납품 프로필"의 상영 값을 쓴다 |

## 작업 위치

원본 `SKILL.md:46-50`.

모든 작업 파일은 프로젝트 폴더 아래에 만든다. 시스템 임시 폴더(/tmp, /private/tmp)와 세션 scratchpad에는 아무것도 저장하지 않는다. 세션이 끝나면 임시 폴더가 지워져 재생성 명령·검수 시트·생성 이미지·나레이션 테이크를 다시 쓸 수 없게 된다. 검수용 스틸과 시트는 `<프로젝트>/qa/`, 중간 렌더는 `<프로젝트>/out/`에 둔다.

프로젝트 폴더는 사용자가 지정하지 않으면 현재 작업 폴더 아래에 영문 소문자 이름(예: `<주제-slug>/`)으로 만든다.

## 프로젝트 파일

`new_project.py`가 만드는 폴더는 `research/`, `assets/`(img, photos, gen, cutout, logo), `audio/`(vo, music, sfx), `reel/`, `qa/`, `out/`와 `project.json`(ratio, width, height, fps, duration)이다.

| 파일 | 만드는 쪽 | 쓰는 쪽 |
| --- | --- | --- |
| `concept.md`, `storyboard.md`, `research/` | plan-video | 모든 leaf, 제작노트 |
| `script.json` | plan-video(원고), prepare-video-audio(음악·효과음) | `narrate.py`, `timeline.py`, `qa_check.py --script` |
| `audio/vo/*.mp3`와 정렬 정보 | `narrate.py` | `timeline.py`, `mix.py` |
| 음악 파일·`analysis.json`, 제공자별 원본 | prepare-video-audio가 선택한 음악 경로 | `timeline.py`, `mix.py`, 크레딧 |
| `timeline.json` | `timeline.py` | `mix.py`, `finish.py`, `motion_check.py`, `qa_check.py` |
| `reel/timeline.js` | `timeline.py`(사람이 고치지 않는다) | 장면 코드(`window.TL`) |
| `reel/` 장면 코드·`assets/` | build-video-scenes | `render.mjs`, `render_pieces.py` |
| `out/video.mp4`, `audio/mix.wav` | `render.mjs`, `mix.py` | `finish.py` |
| `out/<제목>_<길이>s*` | `finish.py` | `qa_check.py`, 납품 |
| `qa/critique_NN.md`, `qa/qa_report.md`, `qa/final_sheet*.png` | critique-video, `qa_check.py` | 납품 판정 |

## 편집 프로젝트 파일

촬영본·사진·생성 클립을 이어 붙이는 영상(`edit-video`)은 `new_project.py`의 폴더에 아래를 더한다. 장면 코드(`reel/`)는 타이틀·카드를 엔진으로 만들 때만 쓴다.

| 파일 | 만드는 쪽 | 쓰는 쪽 |
| --- | --- | --- |
| `footage/manifest.json` | prepare-footage(`footage.py probe`) | edit-footage, 재료 시트, 정리 |
| `footage/norm/` | prepare-footage(`footage.py normalize`, `conform`) | edit-footage. 원본이 지워지면 이 사본이 정본이다 |
| `stt/*.stt.json` | prepare-footage(받아쓰기) | edit-footage(점프컷·자막 시각), critique-video(대조) |
| `audio/*_analysis.json` | prepare-video-audio(`music_tools.py analyze`) | edit-footage(박 격자) |
| `gen/prompts.md`, `gen/takes.md`, `gen/outputs/`, `gen/sheet.jpg` | generate-clips | prepare-footage(맞춤), 제작노트 |
| `edit/edl.json`, `edit/subtitles.json` | edit-footage | 프로젝트 `edit/render.py`, 스토리보드, critique-video |
| `edit/render.py`, `edit/subs.py` | edit-footage(`$S/../assets/edit/`를 복사해 고침, `segcache.py`를 불러 씀) | 다시 렌더 |
| `edit/build/` | 구간 렌더(구간 캐시, 자막 그림, 잇기, 확인용 `edit.mp4`) | deliver-video(`cat.mov`). 정리 때 "후속 작업용" |
| `audio/mix.wav` | 구간 렌더의 믹스 | deliver-video(`finish.py --audio`, `share_copy.py --audio`). 최종 믹스라 보존한다 |

기본 형식은 아래와 같고, 프로젝트가 필요한 필드를 더해도 된다. `edl.json`은 `{fps, size, mute, music, rules, segments}`다. `music`은 `{file, start, offset, gain_db, duck}`이고 `start`는 음악이 시작하는 영상의 초(`timeline.json`·`mix.py`와 같은 뜻), `offset`은 음악 파일에서 시작할 초다. `rules`는 사용자가 말한 배치 규칙의 문장 목록이다(JSON에는 주석이 없다). 맨 위 `mute`는 모든 구간의 기본값이다. 구간 하나는 `{id, kind: shot|photo|generated|card, src, in, out, keep, frames, gain_db, mute, note}`다. `id`는 겹치지 않는다. `src`는 manifest의 `id`나 프로젝트 기준 경로, `in`·`out`은 원본 클립 기준 초, `keep`은 점프컷이 남기는 원본 구간 `[[a, b], …]`(없으면 `[in, out]`), `frames`는 이 구간이 차지할 프레임 수(없으면 `keep` 조각의 프레임 합, 사진은 `out - in`)다. `gain_db`와 `mute`는 믹스에서만 쓴다. `subtitles.json`의 줄은 `{seg, t0, t1, text, style}`이고 `t0`·`t1`은 그 구간 원본 기준 초다. 렌더 템플릿은 `style`이 `sub`인 줄을 영상 시각으로 옮겨 `edit/build/final/edit.srt`에 쓴다. 필드의 쓰임은 `$S/../assets/edit/render.py` 첫머리에 있다.

## 납품 프로필

마스터 하나에서 용도별 사본을 만든다. 절차는 deliver-video, 명령은 `share_copy.py`와 `finish.py`다.

| 프로필 | 음량 | 영상 | 근거 |
| --- | --- | --- | --- |
| 온라인 기본 | -14 LUFS, true peak -1.0 dBTP 이하 | 마스터(장면 렌더 crf17 또는 구간 렌더 x264 slow crf17)와 `finish.py`의 공유용 | 현행 계약 |
| 상영(예배당·예식장) | -16 LUFS, true peak -2.0 dBTP 안팎 | H.264 High, 2패스 12000k, AAC 256k(`share_copy.py --profile screen`). 크기·fps는 마스터 그대로이고 레벨은 그에 맞춘다(1080p30 4.1, 1080p60 4.2) | 2026-12 편집 영상 두 편의 납품값. 현장에서 틀어 본 결과로 조정한다 |
| 카톡 공유 | 마스터와 같음 | H.264 High 4.1 2패스 1650k, AAC 128k(1/5, SSIM 0.978) 또는 HEVC 780k(1/10, SSIM 0.972). 긴 변 1920·30fps를 넘는 마스터는 그 안으로 줄인다. H.264를 780k까지 낮추면 체크무늬가 뭉개진다(SSIM 0.956) | 2분 1080p 편집 영상, 카톡 재생 확인 |
| README·웹 짧은 사본 | 마스터보다 1dB 낮게 넣고 피크 확인 | 10MB 미만 2패스(deliver-video "README·GitHub용 사본") | README 사례 |

상영 프로필이면 믹스를 -16 LUFS로 맞추고 `finish.py`와 `qa_check.py`에 `--lufs -16`을 준다. 카톡 사본의 비트레이트는 영상 길이에 따라 `--kbps`로 바꾼다(3분 35초 영상은 4000k로 110MB였다).

## 음악 경계

영상 소비자가 필요한 파일·필드가 이 경계의 기준이다. op55는 설치본의 현재 문서·도구·산출물을 실행 시 확인한다. 특정 커밋을 실행 조건으로 요구하지 않는다. `828990b`는 최초 이식 검증의 역사적 기준이다.

| 파일·필드 | 계약 |
| --- | --- |
| 음악 파일 | 디코딩 가능한 stereo 오디오. 기본 경로 `audio/music/music.wav`, op55는 48 kHz 24-bit, 내장 합성은 48 kHz 16-bit. 믹서는 48 kHz stereo로 읽는다 |
| `script.json`의 `music.provider` | 실제 사용한 `op55`, `elevenlabs`, `synth`. 기존 프로젝트에 없으면 원본 자료를 확인한다 |
| `script.json`의 `music.file` | 실제 검수한 음악의 프로젝트 기준 경로. 기본은 `audio/music/music.wav`다. `gain_db`, 덕킹, 시작, 자동화 같은 믹스 설정은 showreel 쪽 소유 |
| `analysis.json` | `file`, `duration`, `bpm`, `beats`·`downbeats`·`hits`(초 단위 수 배열), `energy`. `timeline.py`가 `music.start`를 더해 `bar1…`(다운비트)와 `music.hit1…` 큐를 만든다. `--music-analysis`의 상대 경로는 `script.json`이 있는 폴더 기준 |
| op55 전용 원본 | `score.mjs`, `music.meta.json`. meta에는 정확한 격자·섹션·강세·빈틈·credits가 있다. 현재 op55 음악의 크레딧을 영상과 보고에 넣는다. 다른 경로에 이 파일을 요구하지 않는다 |
| API·내장 합성 원본 | `spec.json`, API는 보존할 생성 원본과 plan·모델·사용량 기록. 출처·크레딧은 제작노트로 전달한다 |
| 화면의 음악 에너지 | `timeline.py`가 `music.file`의 WAV에서 소리 크기 곡선을 다시 계산해 `reel/timeline.js`에 넣는다. `analysis.json`의 `energy`를 그대로 쓰지 않는다 |
| 믹스 | MGS의 `mix.py`가 음악을 -16 LUFS로 맞춘 뒤 gain·덕킹을 적용하고 나레이션 대 배경 표를 만든다. `--verified-music`으로 검수한 WAV와 타임라인의 음악을 대조한다. 믹스 실패·빈 표·누락 줄은 미측정이다. op55 마스터 음량과 영상 목표 음량은 별개다 |

`timeline.py`는 빠진 필드에 기본값을 쓰는 부분이 있다. 그래서 음악을 받을 때 `../prepare-video-audio/references/music.md`의 수락 기준으로 실제 파일·유효 JSON·유한한 수와 배열·길이·경로를 확인한다. op55의 정확한 격자는 그대로 쓰고, API·내장 합성은 최종 파일을 분석한다. 추정 격자에 정확한 박·마디 정렬을 보장하지 않는다. 하나라도 어긋나면 중단하고 원인을 돌려준다.
