# Changelog

Changes are grouped using [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versioned using [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed (breaking)
- 범위를 모션그래픽에서 영상 제작 전체로 넓혔다. mode 이름을 `showreel-mode`에서 `video-mode`로, `create-video` playbook을 `motion-video`로 바꾼다. 0.1.x를 쓰던 작업 폴더는 새 버전을 설치한 뒤 `npx skills@1.7.4 remove showreel-mode`로 옛 mode를 지운다. adapter 이름 `resolve-showreel-tools`는 그대로다.

### Added
- `edit-video` playbook: 촬영본·사진·생성 클립이 구성과 시간축을 정하는 새 영상(릴레이, 행사 기록, 축가·추모 몽타주, 인터뷰 컷 편집). 말 갈래(받아쓰기 시각)와 음악 갈래(박 격자와 가사 타이밍), 촬영 전 콘티에서 멈추는 분기를 둔다.
- `prepare-footage`: 재료 목록(`footage.py probe`, 회전·HDR·색 범위·촬영일), HDR→SDR(`avconvert`, ffmpeg 톤매핑), HEIC·EXIF 회전 정규화, 재료 시트, 받아쓰기 경로, 생성 클립 규격 맞춤(`footage.py conform`).
- `edit-footage`: 편집 목록(`edit/edl.json`)과 자막 파일, 점프컷·음악 칸 기준, 스토리보드 시트, 자막·카드, 구간 렌더(`segcache.py`), 편집 믹스. 2분 영상에서 처음 렌더 186초 → 87초, 자막 한 줄 수정 85초 → 13초로 잰 기록을 함께 둔다.
- `generate-clips`: 생성형 비디오 경로(Google Flow 브라우저, Gemini API는 미확인), 마지막 프레임을 이어 쓰는 사슬 설계, 프롬프트 규칙, 변형 고르기와 생성 기록. 실존 인물의 얼굴·목소리·입모양은 생성하지 않는다.
- adapter `segcache.py`의 잇기 전 검사(`check_joinable`): 구간마다 코덱·크기·색 범위·프레임레이트가 다르면 잇지 않고 어느 구간인지 알린다. 해시 규칙은 그대로다.
- adapter `share_copy.py`와 납품 프로필(온라인 −14 LUFS, 상영 −16 LUFS·12 Mbps, 카톡 H.264 1650k·HEVC 780k). `finish.py`·`qa_check.py`에 `--lufs`를 더한다.
- `cleanup.py`가 편집 구간 캐시(`edit/` 아래 모든 `build/`)를 후속 작업용 후보로 분류하고, 그 안의 최종 믹스(`mix*.wav`, 스템 제외)는 남긴다.
- adapter `assets/edit/`: 바로 돌릴 수 있는 편집 렌더 템플릿(`render.py`, `subs.py`). 촬영본 점프컷, 사진, 생성 클립, 자막, 음악 덕킹, 2패스 `loudnorm` 믹스(`audio/mix.wav`)를 처리하고 바뀐 구간만 다시 만든다. `--mix`로 이미 만든 믹스를 얹는다.
- `scripts/test_footage.py`: 합성 미디어로 색 행렬, 구간 소리 길이, 잇기, 캐시 정리, 정규화, 납품 사본, 렌더 템플릿을 검사한다. CI에서 돌린다.
- preflight가 버전을 읽지 못한 op55 설치본에 갱신 명령을 고칠 것으로 보인다. 실행은 막지 않는다.
- plan-video에 편집 영상 요청 읽기, 장르 기준표, 레퍼런스 다루기를, prepare-video-audio에 사용자가 준 음원 분석을, critique-video에 편집 점검을, deliver-video에 편집 영상 마감을 더한다. revise-video의 무효화 표에 편집·생성 클립 행을 더한다.

### Fixed
- op55의 두 진입(`btv-mode`, 베타 `mz-mode`)을 문서에 적고 어느 쪽도 중첩하지 않는다고 밝혔다. `op55-mode` 사본을 정리하는 명령을 안내에 더했다.
- music.md가 빈틈을 악보 gaps에 넣고 다시 렌더하라고만 해서, compose가 쓰지 않으면 같은 WAV가 나오던 점을 적었다. 다시 렌더한 WAV의 hash가 같으면 반영되지 않은 것이다.
- DESIGN.md의 낡은 두 줄(op55 0.2.0 릴리스 전, adapter 이름을 op55 `verify.py`가 쓴다).
- 색 행렬 태그가 없는 HD 영상의 색이 구간 렌더에서 조금 바뀌던 문제. `segcache.sdr_head`가 BT.709로 읽게 하고 `footage.py conform`·`share_copy.py`도 쓴다. `footage.py probe`가 `color_space`를 적는다.
- 구간 소리가 그림보다 짧거나 길면 이을 때마다 어긋남이 쌓이던 문제. `segcache.audio_fit`으로 맞추고, `check_joinable`이 1ms 넘게 다르면 멈춘다.
- `footage.py normalize`가 생성 클립 맞춤 사본을 원본으로 되돌리고, 다시 돌릴 때마다 사본을 새로 써서 구간 캐시를 무효로 만들던 문제. 원본보다 새 사본은 두고(`--force`로 다시), `.part`에 쓴 뒤 이름을 바꾼다.
- 손상된 사진이 정규화·재료 시트를 멈추고, 지원하지 않는 형식이 말없이 빠지던 문제. 읽기 실패로 적고 건너뛴 파일 이름을 보여 준다. `.3gp`·`.mpg`·`.m2ts`·`.wmv`·`.bmp`를 읽는다.
- HDR 사본이 가로 크기에서만 `avconvert` 프리셋을 고르던 문제(긴 변으로 고른다)와 톤매핑 출력의 홀수 크기.
- `footage.py conform`이 다른 폴더의 같은 파일 이름을 덮어쓰던 문제. manifest id로 이름을 붙인다.
- 시간대가 다른 촬영일을 글자 순으로 정렬하던 문제.
- 스토리보드가 점프컷을 무시해 길이를 틀리게 적고, 경로를 실행 위치 기준으로 찾던 문제. 렌더와 같은 길이 규칙을 쓰고 프로젝트 기준으로 찾으며, 없는 파일과 `rules`를 보여 준다.
- `concat_copy`가 작은따옴표가 든 경로에서 멈추던 문제, 구간 캐시 정리가 이름이 겹치는 다른 구간과 쓰고 있는 판을 지울 수 있던 문제, 빈 자막·구간 밖 자막이 알 수 없는 오류로 끝나던 문제.
- `qa_check.py --edit`이 모션그래픽 문구를 그대로 쓰던 문제. `finish.py`의 음량·피크 판정을 `qa_check.py`와 맞췄다(±1 LU, 공유용은 피크 때문에 낮춘 만큼만 넓힌다). `share_copy.py`가 true peak −1 dBTP를 넘으면 음량을 낮춰 소리를 다시 만들고, 범위·색 행렬을 실제로 바꾼다.
- 유료 받아쓰기(`--stt`)를 부르는 단계에 승인 규칙을 적었다. 공개 문서에서 요금제·잔액과 개인 일정을 뺐다.
- 렌더 템플릿의 점프컷이 25fps·29.97fps 원본에서 계획한 프레임보다 한두 프레임 밀리던 문제. 원본을 먼저 출력 fps로 바꾼 뒤 프레임 번호로 자르고, 소리는 같은 경계의 샘플 번호로 자른다. 소리가 그림보다 늦게 시작하는 원본은 앞을 무음으로 채워 간격을 지킨다.
- 구간 `mute`·`gain_db`가 오디오 프레임 단위로 적용돼 경계 근처 수십 ms가 새던 문제. 구간 경계 샘플에서 정확히 바꾼다.
- 화소 비율이 1이 아닌 원본(DV, 일부 캠코더)이 좁게 찍히던 문제(템플릿, `conform`). 정사각 화소로 편다.
- `music.start`가 무시되던 문제와 `music.offset`이 없던 문제. 영상 시각과 음원 안의 시작점을 따로 적는다.
- `--mix`로 준 믹스가 그림보다 짧으면 그림을 잘라 버리던 문제. 멈추고 길이를 알린다. 템플릿이 믹스 음량·피크를 재서 보여 주고, 자막을 `edit.srt`로 함께 쓴다.
- 긴 자막이 세로 화면 밖으로 나가던 문제. 폭에 맞을 때까지 글자를 줄이고, 한글 글꼴이 없으면 알 수 없는 그림 대신 오류로 멈춘다. CI에 `fonts-nanum`을 설치한다.
- 렌더 템플릿이 HDR 원본을 SDR 태그만 붙여 쓰던 문제. 정규화 사본을 쓰라고 알리고 멈춘다. `footage.py conform`과 `share_copy.py`는 HDR 입력을 먼저 톤매핑한다.
- 재료 id가 다른 manifest의 id와 겹치거나 대소문자만 다를 때 다른 재료를 가리키던 문제, `.` 으로 시작하는 파일을 manifest로 읽던 문제, 렌더 템플릿과 스토리보드가 manifest를 다르게 읽던 문제.
- `normalize --force`가 생성 클립 맞춤 사본을 원본으로 되돌리던 문제와 `probe`가 그 기록(`norm_by`)을 지우던 문제. 사본을 숨은 임시 파일에 쓰고 바꿔, 임시 이름이 다른 사본과 겹치지 않는다. `conform`의 출력이 원본 자리면 멈춘다.
- JPEG의 EXIF 시간대 태그를 무시하던 문제, 스토리보드가 30fps로 길이를 세고 잘린 앞부분을 썸네일로 쓰던 문제.
- 소리가 그림보다 늦게 시작하는 구간을 잇기 전 검사가 통과시키던 문제, 손상된 자막 그림 캐시를 그대로 쓰던 문제.
- `share_copy.py`가 1080p60 마스터에 레벨 4.1을 적어 일부 기기가 거부할 수 있던 문제, `.<이름>.pass`로 시작하는 다른 파일을 지울 수 있던 문제, SSIM을 다른 크기의 원본과 비교하던 문제. 레벨을 크기·fps로 정하고 카톡 프로필은 긴 변 1920·30fps로 줄이며, 2패스 로그는 임시 폴더에 둔다.
- `finish.py`가 공유용 사본의 음량 범위를 피크 때문에 낮춘 만큼 넓혀 크게 벗어난 사본을 통과시키던 문제. ±1 LU로 판정하고 낮춘 양은 따로 적는다. `finish.py`·`qa_check.py`·`share_copy.py`가 무음(−inf)에서 멈추던 문제. `qa_check.py`는 무음을 고칠 것으로 올린다.
- `cleanup.py`가 편집 목록(`edit/**/edl.json`)이 쓰는 음악을 안 쓴 테이크로 분류하던 문제.
- `eleven.py stt`가 영상 파일을 그대로 올리던 문제와 결과 폴더가 없으면 유료 호출 뒤에 실패하던 문제. 소리만 뽑아(모노 16 kHz, 메타데이터 없음) 올리고 폴더를 먼저 만든다.
- 덕킹을 켠 편집 믹스에서 말이 음악보다 늦게 처리되면 음악이 중간에 끊기던 문제(ffmpeg 7 이후, 실행마다 다름). `sidechaincompress`의 두 입력을 무음으로 늘이고 덕킹 뒤에 길이를 자른다.
- 임시 파일을 거쳐 쓴 사본과 manifest가 소유자만 읽을 수 있는 권한(0600)으로 남던 문제. umask에 맞는 권한으로 쓴다.

### Changed
- 저장소를 public으로 전환했다(2026-11-26). 비공개 작업 폴더를 인용하는 dry-run 판정 원문(`docs/dryrun/`)을 빼고, 비공개를 전제한 문장을 고쳤다(#15). playwright-core를 1.65.1로 올렸다(#13). GitHub 경로 설치를 확인했다.

### Added
- revise-video에 언어판(장면 코드 하나, `reel/i18n.js`와 `reel_<lang>/index.html`의 `window.LANG`, 그 언어의 자료만, 영어판 한글 0건 확인), 짧은 판, 나레이션 추가판 분기를 더한다. deliver-video에 10MB 미만 README·GitHub용 사본(2패스 x264, 첫 프레임이 포스터, 900px 플레이어 글자 크기) 절차를 더한다.
- `vo_split.py`: 사용자가 한 파일로 녹음한 나레이션을 줄별 클립(`audio/vo/<id>.mp3`, `.align.json`, `report.json`)으로 나눠 `timeline.py`로 바로 잇는다. 받아쓰기가 있으면 단어 시각으로, 없으면 소리 크기와 macOS `say` 기준 낭독의 MFCC·DTW 거리로 줄을 찾고 다시 읽은 줄은 마지막 테이크를 쓴다. `--timeline`은 줄 길이 대 장면 표를 낸다. prepare-video-audio에 녹음 원고 형식, 길이 선택지, `--sfx-duck 0.8` 기준을 더한다.
- `text_probe.mjs`: 초안의 화면 글자를 시간에 따라 읽어 글 덩어리마다 다 보이는 시간과 필요한 시간(공백 제외 한국어 초당 6자, 영어 초당 10자)을 비교하고 ✗ 줄을 낸다. `--groups`는 같이 뜬 여러 줄 캡션을 합쳐 보고, `--no-hangul`은 영어판 화면 글자의 한글을 찾는다. critique-video의 "읽는 시간"과 engine.md의 "읽기 대기와 카메라 호흡"이 쓰는 법을 적는다.
- deliver-video `references/poster.md`: 영상과 함께 낼 안내 포스터. 그림은 이미지 모델이 만들고 글자는 HTML로 조판해 `capture.mjs`로 렌더한다. 서체 한 가족, 글자색과 강조색 두 가지, 가장 작은 글자 크기, 세로판과 가로판을 읽히게 하기 위한 기준으로 적는다.
- `capture.mjs`: 실제 제품 화면을 2배율 스틸·전체 페이지·프레임 단위 스크롤로 찍는다. 설정 파일 하나가 기록이 되고, 로그인 전용 임시 프로필(사용자가 직접 로그인, 촬영 뒤 `forget`으로 삭제), 찍기 전 실명 가리기, `manifest.json` 크기 기록을 지원한다. 로컬 HTML 포스터 렌더에도 쓴다. 사용법은 build-video-scenes의 `references/capture.md`.

### Changed
- 제품 화면은 실제 화면 캡처를 먼저 쓰고, 캡처할 수 없을 때만 코드 목업을 그려 화면에 밝힌다. 정보 영상의 콘셉트 비교에 "실제 자료" 기준을 더하고 비유는 이름 짓기·도입에만 쓴다.
- 카피 규칙에 보는 사람이 알 수 없는 맥락(공개되지 않은 문서, 제작 일화)을 화면과 크레딧에 넣지 않는다는 줄을 더한다.
- 제품 소개·설명·행사 안내·강의처럼 정보를 전하는 영상은 만들기 전에 의도·핵심 메시지·내용 흐름 표를 제안해 사용자와 합의한다. 콘셉트와 아트 디렉션은 계속 Claude가 정하고, 쇼릴처럼 보여 주는 영상은 그대로 진행한다.
- 저장소 이름 변경(`motion-graphic-skills` → `lightplay`)에 맞춰 기여·지원 링크, 이슈 템플릿, 설치 확인 명령, 문서 제목을 고친다. 당시를 적은 기록의 옛 이름은 유지한다.
- op55의 공개 출력 계약만 소비하고, WAV 일치 확인과 나레이션 대 배경 검사를 MGS 믹서로 모은다. 옛 설치 이름을 거부하고 사용 버전 또는 버전 미확인을 기록한다.
- 음악 생성을 op55 런타임 발견 기본, ElevenLabs Music BYOK 선택, 내장 합성 fallback으로 변경한다. 기존 외부 Music API 금지 정책과 op55 커밋 의존을 정리한다.
- Upgrade the local renderer's Playwright dependency from 1.63.0 to 1.64.1.

### Fixed
- `cleanup.py`가 최종 믹스 `audio/mix.wav`까지 지울 목록에 올려 매번 파일을 하나씩 지워야 했다. 규칙 표 하나로 다시 써서 최종 믹스·영상이 쓰는 음악·판별 보존 음악을 남기고, 후보를 "다시 안 쓸 것"과 "후속 작업용"(무음 렌더, 렌더 조각, 음악 스템, 녹음 원본)으로 나눈다. `--apply`는 휴지통으로 옮기는 것이 기본이고 `--trash`는 없앴다. `--followup`, `--delete`, `--trash-dir`를 더했고 `scripts/test_cleanup.py`를 CI에서 돌린다.
- 옛 프로젝트 복원은 미추적 파일에 보관본을 쓰고, 현재 엔진과 다른 파일은 diff와 제작노트로 판별한 뒤 불명확하면 한 번 질문한다.
- 옛 프로젝트 재렌더 진입에 엔진 상태 확인을 추가하고, 복원 뒤 Git 상태를 세 경로로 한정하며 `.restore/`를 프로젝트 커밋에서 제외한다.
- 덮이거나 누락된 추적 엔진은 원본 `git checkout --`와 같은 index 버전을 보관한 뒤 복원해 스테이징된 엔진 변경도 유지한다.
- deliver-video audio-only refinish no longer reruns `finish.py` under the master's name. It always writes a new name (`_r2`), so the existing master is kept until the new QA passes.
- deliver-video audio-only refinish now compares the per-line narration-over-bed table from `mix.py` with the previous mix. `qa_check.py` does not check that table, so a louder bed could pass QA.
- The shared SFX library location now matches `sfx_library.py`: `--lib`, then `SHOWREEL_SFX_LIBRARY`, then `$CLAUDE_PROJECT_DIR/sfx-library`. Without any of these the script stops, and the docs say to pass `--lib` before the subcommand.

### Changed
- 시나리오 7의 독립 정적 dry-run 라운드 3·4와 관찰별 처리 근거를 기록하고, 확정 회귀 0과 전체 수용 분류의 판정 불가를 구분해 설계·검증 문서를 갱신한다.

## [0.1.0] - 2026-10-24

### Added
- Contribution, conduct, security, support, and release-readiness documentation.
- A development version source and explicit release verification checklist.

### Changed
- README installation and third-party license guidance reviewed for reproducibility and scope.

This is the first versioned code release. Earlier development history remains available in Git. Cross-repository integration and model/media quality are not guaranteed by structural or installation checks.
