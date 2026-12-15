# Lightplay 설계

Status: implemented. 구조·설치·정적 흐름은 검증했고 실제 제작 품질은 unverified다(아래 "검증 기록"과 "확인하지 못한 것").

한 줄 철학: 주제에서 콘셉트를 세우고, 화면은 렌더한 증거로 판정하며, 오디오와 화면은 이름 붙은 큐로 묶어 늦은 수정을 싸게 만든다.

이 저장소는 showreel 단일 skill(`307b3fd8407feca15c7bd74a089276e8002b204c`, 이 저장소 첫 커밋 `374df70`)을 meta-harness 구조의 skillset으로 옮긴 것이다. 설계 원안은 meta-harness 저장소의 `examples/showreel/plan.md` 1~7절이며, 아래 "이번 결정으로 대체"에 적은 것만 바꿨다.

저장소 이름은 `motion-graphic-skills`에서 `lightplay`로 바뀌었다. 당시를 적은 기록(결정 표, dry-run 기록, 검증 기록의 실행 링크)은 옛 이름을 그대로 둔다.

2026-12에 범위를 모션그래픽에서 영상 제작 전체로 넓혔다. mode를 `showreel-mode`에서 `video-mode`로 바꾸고, 편집 영상 playbook과 재료·편집·생성 leaf 셋을 더했다. 근거와 결정은 아래 "영상 제작으로 넓힘"에 있다.

## 범위

한국어 영상을 기획부터 납품까지 만들고, 만든 영상을 피드백대로 고친다. 화면을 코드(DOM·캔버스·WebGL·3D)로 그리는 모션그래픽, 촬영본·사진·생성 클립을 말이나 음악에 맞춰 이어 붙이는 편집 영상, 그리고 둘을 섞은 영상이 대상이다. 슬라이드·PDF만 만드는 일, 음악만 만드는 일(op55), 앱·웹에 넣을 애니메이션 에셋 제작은 범위가 아니다. 0.1.x는 모션그래픽만 다뤘다(원본 `SKILL.md:3`).

## 결과물과 판정

| 구분 | 계약 |
| --- | --- |
| 납품 파일 | `out/<제목>_<길이>s.mp4`, `_공유용.mp4`, `_포스터.jpg`, 나레이션이 있으면 `.srt`, 프로젝트 루트 `제작노트.md` |
| 재현 근거 | `concept.md`, `storyboard.md`, `research/`, `script.json`, `timeline.json`, `reel/`, `assets/`, 오디오 원본, `qa/critique_NN.md`, `qa/qa_report.md`, `qa/final_sheet*.png`. 편집 영상은 `footage/manifest.json`, `footage/norm/`, `stt/`, `gen/`, `edit/edl.json`, `edit/subtitles.json`, `edit/render.py` |
| 에이전트 완료 | 납품 파일 존재·규격, 구간별 비평이 모두 "유지", 최종 시트 열람, 수치 보고의 "고칠 것" 처리, 출처·크레딧·재생성 명령·대체 경로·사람 확인 요청 |
| 사람 판정 | 전체 연속 시청(리듬·가독성·의도 전달), 스피커·이어폰 청취(음질·대사·취향) |
| 납품 요청 문장 | "위 마스터 파일을 처음부터 끝까지 보고, 스피커나 이어폰으로 소리도 확인해 주세요. 저는 프레임과 수치·STT로 확인했으며 직접 청취하지 않았습니다." 끝내지 못한 항목은 따로 적는다 |
| 재개 상태 | 프로젝트 `PAUSE.md`(끝난 것, 진행 중, 다시 시작하는 순서) |

출처: 원본 `SKILL.md:43,203,243-252`, `references/qa.md:117-173`. 모션·QA 스크립트의 정상 종료만으로 완료라고 쓰지 않는다. 사람이 감독 역할을 유지하므로 비평용 mode를 따로 두지 않고, 기존의 맥락 없는 독립 비평을 critique-video 안에 보존한다(`SKILL.md:205`).

## 구성

| 요소 | 이름 | 채택 이유 | 원본 출처 |
| --- | --- | --- | --- |
| mode | `video-mode` | 자연어 진입, 브리프, 결과물·완료·사람 판정, playbook 선택, 진행 장부 | `SKILL.md:1-64`. 2026-12 `showreel-mode`에서 이름 변경 |
| playbook | `motion-video` | 코드로 그리는 새 프로젝트: 0~11단계 전체 | `SKILL.md:52-264`. 2026-12 `create-video`에서 이름 변경 |
| playbook | `edit-video` | 재료가 구성과 시간축을 정하는 새 프로젝트: 출발 상태(재료 또는 촬영 전)와 무효화 단위(편집 구간, 생성 사슬)가 다름 | 2026-12 편집 영상 두 편 |
| playbook | `revise-video` | 기존 프로젝트와 피드백: 출발 상태와 무효화 범위가 다름 | `SKILL.md:149,160,235,283`, `references/qa.md:159-162`, 편집 행은 2026-12 측정 |
| adapter | `resolve-showreel-tools` | 스크립트·엔진 자원 한 벌 소유, `S`·`O` 경로 해석, 점검, 새 프로젝트·옛 프로젝트 복원 분기, 공유 계약 | `SKILL.md:64-76,98-106`, `scripts/preflight.py:20-27` |
| leaf | `plan-video` | 요청 읽기·콘셉트·조사·구성·원고 | `SKILL.md:78-124`, `references/brief.md`, `story.md` |
| leaf | `prepare-video-audio` | 음악 경로 선택·나레이션·효과음·타임라인 | `SKILL.md:126-160`, `references/audio.md` |
| leaf | `build-video-scenes` | 이미지·스타일 프레임·장면 코드 | `SKILL.md:162-189`, `references/{images,design,engine,techniques}.md` |
| leaf | `prepare-footage` | 재료 목록·HDR·HEIC·회전 정규화·재료 시트·받아쓰기·생성 클립 맞춤 | 2026-12 편집 영상 두 편, 작업 폴더 로컬 `edit-footage` 1·2단계 |
| leaf | `edit-footage` | 편집 목록·점프컷·음악 칸·자막·카드·구간 렌더·편집 믹스 | 작업 폴더 로컬 `edit-footage` 3~7단계와 `segcache.py` |
| leaf | `generate-clips` | 생성형 비디오 경로·사슬 설계·프롬프트·변형 고르기·기록 | 2026-12 릴레이 영상의 Flow 생성 기록 |
| leaf | `critique-video` | 초안 렌더·시트·움직임 검사·비평 반복 | `SKILL.md:191-209`, `references/qa.md:12-103` |
| leaf | `deliver-video` | 최종·조각 렌더, 믹스, 마감, 자동 검수, 납품 보고, 정리 | `SKILL.md:211-264`, `references/qa.md:104-194` |
| principle | `principle-concept-before-template` | 화면을 도구 목록이 아니라 주제에서 고름 | `SKILL.md:27-31,86-94`, `references/design.md:15-43` |
| principle | `principle-judge-rendered-evidence` | 코드·종료 코드가 아니라 렌더한 프레임·수치 표·외부 비평으로 판정 | `SKILL.md:203-207`, `references/qa.md:23,33-55` |
| principle | `principle-stable-cues-late-surfaces` | 큐·격자를 고정해 표면 수정을 싸게, 소비값이 바뀌면 다시 렌더 | `SKILL.md:147-150,185`, `references/engine.md:35-36,66-67` |

기각한 후보와 대체 위치:

- 조사·브리프·스토리보드 leaf 분리: 독립 직접 호출 사례가 없다. `plan-video`의 references로 충분하다.
- 음악 작곡 leaf·작곡 mode: op55를 쓸 때는 그 설치본이 소유한다. 대안은 기존 ElevenLabs·합성 helper를 재사용하며 별도 음악 mode를 만들지 않는다.
- 비평 mode: 사람의 역할 전환이 없다. 독립 비평은 `critique-video`의 단계다.
- 규격 파생 playbook: 반복되는 독립 흐름이 확인되기 전까지 `revise-video`의 분기다.
- 운영 adapter(resolve-capability): 운영 어휘는 하위 agent, 백그라운드 실행 둘이다. 셋 이상이 필요해지면 검토한다.
- 스타일별 mode(모션그래픽·편집·강의): 어느 스타일이든 사람은 의뢰하고 완성본을 보고 판정한다. 역할이 같으니 mode를 나눌 근거가 없다. 강의처럼 한 스타일이 두 흐름(슬라이드형·녹화형)에 걸치기도 한다.
- 스타일별 playbook(강의·행사·축가): 같은 흐름에 기준만 다르다. plan-video의 장르 기준표로 둔다.
- 말 편집·음악 몽타주 playbook 분리: 시간축의 출처만 다르다. `edit-video`의 갈래 표로 둔다.
- 생성 단편 playbook: 생성 뒤의 흐름(고르기 → 편집 → 렌더)이 `edit-video`와 같다. 재료 출처 "생성"으로 둔다.
- 에셋 mode(asset-mode): 앱·웹에 넣을 에셋 제작은 영상 제작이 아니다(2026-12-15 사용자 결정). 영상에 들어갈 재료는 그것을 쓰는 leaf가 만든다(이미지 build-video-scenes, 클립 generate-clips, 소리 prepare-video-audio).
- 같은 틀로 여러 편(make-series): 근거가 한 건이다. 두 번째 사례가 생기면 다시 본다.

## 파일 경계와 op55

- 실행 자원(`scripts/`, `assets/`)은 `resolve-showreel-tools`가 원래 상대 배치(`scripts/../assets`) 그대로 한 벌 소유한다. 다른 leaf는 제목 바로 아래 `Read ../resolve-showreel-tools/SKILL.md`로 adapter를 읽고 그 경로를 쓴다.
- 기술별 reference는 담당 leaf가 소유한다. 다른 leaf가 필요하면 그 경로를 읽는다(`qa.md`는 critique-video, 믹스 기준이 든 `audio.md`는 prepare-video-audio).
- op55 지원 기준은 0.2.0 이상과 resolve-op55-tools 구조다. 0.2.0은 `v0.2.0` 태그로 릴리스됐다. 버전 정보를 제공하지 않는 설치본은 실제 경로와 "버전 미확인"을 기록하고, preflight는 갱신 명령을 고칠 것에 보인다. 버전 숫자로 실행을 차단하지 않고 실제 파일의 수락 기준으로 판정한다. op55의 진입은 `btv-mode`와 베타 `mz-mode`이며 어느 쪽도 중첩하지 않는다. 베타인 소리 라이브러리 계약에는 기대지 않는다.
- 공유 계약(결과물 기준, 기술 기본값, 작업 위치, 프로젝트 파일, 편집 프로젝트 파일, 납품 프로필, 음악 경계 필드)은 `resolve-showreel-tools/references/contract.md` 한 곳에 둔다. 생성 경로의 화면 단계·단가는 같은 폴더의 `references/generation.md`에 확인 날짜와 함께 둔다.
- 로컬 받아쓰기 엔진(mlx-whisper 등)은 OS와 하드웨어를 타서 패키지에 넣지 않는다. adapter는 `STT_TOOL`과 작업 폴더의 `tools/stt/stt`를 찾고, 없으면 승인 뒤 Scribe를 쓴다.
- adapter 이름 `resolve-showreel-tools`는 유지했다. 작업 폴더 문서와 완성 프로젝트의 스크립트가 이 경로를 쓴다. op55는 0.2.0부터 이 경로를 쓰지 않는다.
- 최초 이식의 정적 dry-run은 op55 `828990bb00ed1b887bb29d79710006c3c4bec526`을 기준으로 했다. 현재 실행은 특정 커밋을 요구하지 않고 설치된 op55 문서·도구·파일 계약을 확인한다. 사용 경로와 확인 가능한 버전은 제작노트에 남긴다.
- 음악은 op55 기본, 선택한 ElevenLabs Music BYOK, 내장 합성 fallback의 세 경로다. 선택·실패·수락 기준은 `skills/prepare-video-audio/references/music.md`가 소유한다. 공통 계약은 음악 파일·analysis와 출처다. 악보·op55 meta는 op55에만 요구한다. 옛 단일 skill 문서 경로를 허용하던 transition 두 건은 제거했다.
- 스크립트 이동 뒤 예전 설치 경로 탐색에 기대지 않는다. adapter가 `S`(이 skillset의 scripts)와 `O`(op55 scripts)의 실제 절대 경로를 확인하고, 환경 점검에 `OP55_SCRIPTS`를 명시한다. 나레이션 대 배경 검사는 MGS의 `mix.py`가 소유하며 op55에 믹서 경로나 타임라인을 전달하지 않는다. 전역 env와 사용자 설정은 바꾸지 않는다.

## 이식 결과

이 절의 바이트 대조 표는 최초 이식 시점의 기록이다. 이후 음악 경로 변경과 현재 검증은 [음악 검증 기록](docs/music-validation.md)에 있다.

원본 `SKILL.md`의 0~11단계와 지킬 것·자주 생기는 문제·참조 표는 [이식 장부](docs/migration.md)의 A01~A28로 모두 새 위치에 옮겼다. references 8개, scripts 22개, assets 5개를 담당 skill로 옮겼고 `migration.pending`은 0건이다. 원본 명령 35개는 [명령 스냅샷](docs/command-snapshot.md)에 보존했다. 현재 `command_snapshots`는 활성 명령 30개를 대조한다. op55 전용 명령 5개는 설치본의 현재 문서·도구 경로로 확인하므로 고정 문자열 검사를 종료했다.

| 대상 | 결과 |
| --- | --- |
| scripts 22개, assets 5개, references/design.md (모두 28개) | `374df70`과 바이트가 같다 |
| references 7개 | 경로 문장과 검사기 표기만 바꿨다(줄 목록은 이식 장부). 인계 조건 "원본 바이트 유지, 경로 문장만 다시 씀"과 다른 점은 검사기 표기 13줄(긴 대시 10줄, API 경로 2줄, 인라인 `/tmp` 1줄)이다. 구조 검사기의 LONG_DASH·REF 규칙을 우회하지 않으려고 뜻을 바꾸지 않는 문장부호·표기만 고쳤다 |

## 이번 결정으로 대체

| ID | 원안(plan.md) | 이번 결정 |
| --- | --- | --- |
| Q3 | upstream report-only 추적(plan §8의 4단계) | 추적 종료. 기준 커밋 `307b3fd`와 MIT 라이선스만 기록한다. `tools/sync.sh`와 report-only 구성은 만들지 않는다 |
| Q7 | meta-harness 작업명, 로컬·push 없음 | 저장소 `ynginkim/motion-graphic-skills`(비공개)로 시작해 `lightplay`로 이름을 바꿨다. mode 이름은 `showreel-mode`. 2026-11-26 사용자 결정으로 공개 |
| Q2 | op55 leaf 호출 | op55는 실행 시 설치본 문서·도구 경로로 연결. 2026-10-25 음악 경로 정책으로 옛 transition 종료 |
| 라이선스 | 해당 없음 | `LICENSE`에 원 저작권 줄을 유지하고 본인 줄 추가. `resolve-showreel-tools/LICENSE` 사본을 `copies`로 바이트 대조 |
| 커밋 | 격리 브랜치 | `main`에서 직접, 단계마다 검사 통과 뒤 커밋·push. force push·PR 없음 |
| 음악 재생성 뒤 화면 재사용 | 원본 `SKILL.md:149` "박 격자가 같으면 화면 재렌더 불필요" | 격자에 더해 화면이 소비하는 큐·히트·음악 에너지 곡선·크레딧 문구를 비교해 정함(plan §3, artifact-graph). `timeline.py`가 WAV에서 에너지 곡선을 다시 계산하기 때문 |
| 정리 | 원본 `SKILL.md:256` "지울 목록부터 본 뒤 정리" | 목록과 합계를 납품 보고에 붙이고, 사용자가 끝났다고 확인한 뒤에만 `--apply`(plan §2·§4, video-creator `CLAUDE.md` "납품 뒤 정리"). 2026-11-13부터 `--apply`는 "다시 안 쓸 것"만 휴지통으로 옮기고, "후속 작업용"(무음 렌더·조각·음악 스템·녹음 원본)은 `--followup`, 영구 삭제는 `--delete`를 더할 때만 한다. 최종 믹스는 후보에서 뺐다 |

## 진입 정책과 언어

name은 영어 kebab-case, description·본문·default_prompt는 한국어다. 식별자와 API는 원어를 유지한다. `video-mode`만 자연어로 진입한다(Claude `disable-model-invocation: false`, Codex `policy.allow_implicit_invocation: true`). leaf와 principle은 명시 호출이다.

<!-- skillset:policy:start -->
| mode | 자연어 자동 호출 |
| --- | --- |
| `video-mode` | `true` |

leaf skill과 principle의 자동 호출은 `false`다.
<!-- skillset:policy:end -->

## 구조 검사

| 검사 | 이 저장소 |
| --- | --- |
| S1 참조·frontmatter·색인·언어·오류 주입 | 적용 |
| S2 설치 경계·등록된 사본 diff | 적용. `LICENSE` 사본 |
| S3 adapter 소비 leaf의 제목 직후 포인터 | 적용. 작업 leaf 8개 |
| S4 제품명 lint·경로별 예외·transition | 적용. 예전 설치 경로·동기화·중첩 호출 문구, 옛 mode 이름, 작업 폴더의 로컬 skill 경로 |
| S5 이전 장부 prune | 적용 |
| S6 명령 스냅샷 대조 | 적용. 역사적 명령 35개 중 활성 명령 30개와 대조. 도메인 스크립트 help는 실행 금지라 기록하지 않음 |
| S7 install smoke | 적용 |
| S8 진입 정책 | 적용 |
| S9 색인 밖 principle 사용 | 적용 |
| S10 미확인 닫을 조건 | 적용 |
| S11 생성 문서·링크 드리프트 | 적용 |
| S12 push CI | 적용 |

## 검증 기록

자세한 표와 판정 원문은 [검증 기록](docs/validation.md)에 있다.

| 층 | 결과 | 근거와 한계 |
| --- | --- | --- |
| 구조 | PASS | `check.py` 오류·경고 0, `selftest.py` 49개, 조건부 검사 오류 주입 5건 실패 확인 |
| 설치 | PASS(로컬 경로, GitHub 경로) | 임시 Git 폴더에 `npx skills add` 복사 설치, 10개 skill, 두 하네스 경로에서 playbook·참조 130개 열람. 2026-11-26 공개 전환 직후 빈 Git 폴더에서 `npx skills@1.7.4 add ynginkim/lightplay -a claude-code -a codex`로 10개 설치, playbook·엔진 파일 존재, 설치본 `preflight.py` 정상 종료 확인 |
| CI | PASS(9028c20, a723dde), FAIL(dd967a3) | 골격 커밋은 원본 루트 `SKILL.md`가 남아 설치기가 skill 하나로 설치해 실패. 이후 해소 |
| 정적 dry-run | 확정 회귀 0, 시나리오 7 전체 분류는 판정 불가 | 별도 판정자 4라운드. 라운드 3에서 발견한 index·HEAD 혼동 회귀를 5f84cc1에서 고쳤다. 라운드 4는 회귀를 찾지 못했으나 보존·질문 분기의 수용 분류를 미확정으로 남겼다. 판정 원문은 내부 기록이라 저장소 밖에 둔다 |
| 영상 제작으로 넓힘(2026-12-15) | 구조·설치·fixture PASS, 사람 판정 unverified | 재료 일부로 만든 편집 fixture에서 도구를 시험하고 문제 세 가지를 고쳤다. 맥락을 분리한 리뷰의 18건을 `test_footage.py`와 렌더 템플릿으로 고쳤다. 새 편집 영상을 처음부터 만들지는 않았다 |
| 실제 제작·청취 | unverified | 이번 범위에서 실행 금지 |

## 이름

2026-12-15에 mode 이름을 `video-mode`로 바꿨다. 범위가 영상 제작 전체가 되었고, mode 이름은 범위를 그대로 말하는 편이 진입과 호출에 낫다. 패키지 이름 Lightplay는 유지한다. 아래는 첫 결정의 기록이다.

mode 이름은 `showreel-mode`로 확정했다(2026-10-24 사용자 결정). 같은 프로젝트에 설치되는 skill끼리 이름이 겹치지 않는지만 보면 되므로 저장소 검색은 하지 않았다.

| 후보 | 뜻 | 아쉬운 점 |
| --- | --- | --- |
| `showreel-mode`(확정) | 출발한 skill과 이어지고 기존 사용자가 알아봄 | 쇼릴 말고 홍보·교육 영상도 만드는데 이름이 좁아 보임. 예전 `showreel` skill과 함께 설치하면 같은 요청을 두고 경쟁 |
| `motion-graphic-mode` | 저장소 이름과 같고 범위를 그대로 말함 | 길다 |
| `motion-video-mode` | 코드로 만드는 영상 전반 | 실사 편집까지 하는 것처럼 읽힐 수 있음 |

## 기본값과 사용자 결정

| ID | 값 | 적용 범위 |
| --- | --- | --- |
| Q1 | `video-mode`만 자연어 진입(2026-12-15, 이전 `showreel-mode`) | 이 저장소 |
| Q2 | op55 독립, 런타임 문서·파일 계약 확인 | 기본 음악 경로. 특정 커밋은 실행 조건이 아님 |
| 음악 경로 | op55 기본, ElevenLabs Music BYOK 선택, 내장 합성 fallback | 2026-10-25 사용자 결정. Suno 제외, 외부 Music 금지 정책 대체 |
| Q4 | 도메인 adapter + 하네스 중립 운영 문장 | 운영 어휘 3개 이상이면 재검토 |
| Q5 | 모션그래픽·편집 영상·수정 3 playbook(2026-12-15, 이전 2개) | 오디오 교체·규격 변경은 수정 분기. 스타일은 장르 기준표 |
| 공개 | 2026-11-26 public으로 전환. 비공개 작업 폴더를 인용하는 dry-run 판정 원문은 저장소에서 뺐다(#15). 과거 커밋은 다시 쓰지 않았다 | 이 저장소 |
| 제작 테스트 위치 | video-creator가 아닌 새 빈 작업 폴더. 예산 때문에 30초 영상으로 시작(2026-10-24 사용자 결정) | 첫 실제 제작 검증 |
| 라운드 2 관찰 | 관찰 1·3·4·5 반영, 2는 보관본 유지. 시나리오 7을 라운드 3·4에서 독립 재판정(2026-10-25) | 복원 분기. 이유와 판정 결과는 [검증 기록](docs/validation.md) |
| Q6 | 성공 경험과 피드백 수확은 사용자가 부를 때만 | 같은 문제가 두 번이면 그 일을 맡은 leaf의 reference에 기록(원본 video-creator 규칙) |

## 영상 제작으로 넓힘

2026-12에 만든 편집 영상 두 편(촬영본 릴레이, 사진·영상 축가 몽타주)과 모션그래픽 프로젝트 15편을 근거로 다시 나눴다.

| 질문 | 결정 | 근거 |
| --- | --- | --- |
| 스타일마다 mode를 둘까 | mode 하나(`video-mode`) | `principle-split-modes-on-role-switch`(meta-harness). 어느 스타일이든 사람의 역할(의뢰 → 시청 판정)이 같다 |
| playbook을 무엇으로 나눌까 | 화면을 얻는 방법: 코드로 그림(`motion-video`), 재료를 이어 붙임(`edit-video`), 고침(`revise-video`) | 출발 상태와 무효화 단위가 다르다. 편집은 재료 정리 → 편집 목록 → 구간 렌더, 무효화 단위는 편집 구간과 생성 사슬 |
| 생성형 비디오 | 재사용 leaf `generate-clips` | 릴레이 영상에서 삽입 컷 5개를 사슬로 생성(308크레딧). 편집·모션그래픽 양쪽에서 부르고 직접도 부른다 |
| 구간 렌더 라이브러리 | adapter `scripts/segcache.py`, 잇기 전 검사 추가 | 2분 영상 처음 렌더 186초 → 87초, 자막 한 줄 85초 → 13초. 축가에서 풀레인지 재료가 잇기를 깨뜨린 일을 검사로 막는다 |
| 납품 프로필 | 온라인 −14, 상영 −16·12 Mbps, 카톡 H.264 1650k·HEVC 780k, README | 두 편집 영상의 납품값과 카톡 재생 확인 |
| 새 principle | 만들지 않음. 기존 세 principle에 편집·생성 문장을 더함 | 새로 바뀌는 판단이 기존 세 판단 안에 있다 |

## 확인하지 못한 것

| 항목 | 상태 | 닫을 조건 |
| --- | --- | --- |
| 실제 영상·음악 품질 | unverified | 승인된 제작 위치에서 새 영상과 수정 사례를 만들고 사용자가 전체 시청·청취 |
| 앱 메뉴 표시와 자연어 진입 | unverified | 설치본을 새 Claude Code·Codex 세션에서 열어 mode 진입과 leaf 명시 호출 확인 |
| op55 leaf 변환 | 정렬함 | 설치본 문서로 경로·명령을 확인하는 방식으로 변경하고 옛 transition 두 건 삭제 |
| 음악 세 경로 실제 품질 | 일부 확인, 외부 호출·청취 unverified | 발견·BYOK 경계·합성 pipeline 테스트와 별개로 실제 op55·ElevenLabs 음악 및 사용자의 전체 청취 확인 |
| 새 세션 경로 시험(진입·원문 todo·leaf 직접 호출) | unverified | 경로 시험 예산이 승인되면 내부 검증 skill을 만들고 새 Claude·Codex 세션 각 1회로 mode 진입, playbook Read, 원문 단계 todo, leaf 직접 호출의 제약 유지를 확인 |
| 복원 보존·질문 분기의 수용 분류 | 독립 판정 불가(라운드 4) | 기존 엄격화와 이번 인계가 허용한 차이를 수용 기준으로 명문화한 뒤 독립 판정 |
| 옛 프로젝트의 실제 복원·폰트 로딩 | unverified | 승인된 실행에서 미추적·staged·누락 파일과 이전 엔진 덮어쓰기를 판별하고 선택 원본과 cmp. 폰트 로그·프레임·보관 폴더의 커밋 제외를 확인 |
| 편집 영상 흐름 전체(`edit-video`) | 부분 확인 | 두 편집 영상의 실제 기록으로 단계를 만들었고 도구는 그 재료로 시험했다. 새 편집 영상 한 편을 이 playbook으로 처음부터 만들고 사용자가 전체 시청 |
| 생성 경로(Flow 화면·단가) | 2026-12-13 관찰 | 매 실행 화면에서 다시 확인. 다르면 `generation.md`를 고친다 |
| Gemini API(Veo) 경로 | unverified | 사용자가 키와 비용을 승인한 첫 사례에서 단가·출력 규격 확인 |
| 생성 클립을 엔진 장면 안에서 재생 | unverified | 엔진 장면에 짧은 영상을 넣고 두 번 렌더해 프레임 차이를 잰다. 그 전에는 장면 사이 구간으로만 쓴다 |
| 모션 영상에 생성 클립을 잇는 결합(`render.mjs --from --to`, 렌더 템플릿 `--mix`) | unverified | 생성 클립이 든 모션 영상 한 편에서 장면 자리, 이음 프레임, 믹스 시각을 확인 |
| 다른 OS의 HDR·HEIC 경로 | 일부 확인 | CI(ubuntu)에서 합성 HLG 클립을 ffmpeg zscale로 톤매핑하는 시험이 통과한다. 실제 촬영본의 재료 시트를 macOS 결과와 비교하는 일과 libheif 경로가 남았다 |
| 생성물 사용 범위(서비스 약관) | unverified | 공개 배포 영상에서 사용자가 서비스 약관을 확인 |
| 원본 엔진·과거 메타데이터의 정보 부재 | 프로젝트별 미확인 | Git·보관본·제작노트·장면 설정 또는 사용자 확인으로 원래 값을 확보. 확인하지 못한 정보를 복원 완료로 보고하지 않음 |
