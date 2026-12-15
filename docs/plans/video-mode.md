Status: implemented on branch `video-mode` (2026-12-15, 커밋 전). lightplay의 skill 파일과 문서를 이 설계대로 고쳤다. 작업 폴더 설치본과 프로젝트 경로 이전은 아직 하지 않았다. 구현에서 정한 세부는 DESIGN.md의 "영상 제작으로 넓힘"에 있다.

# 영상 제작 하네스로 넓히는 설계

Lightplay를 "코드로 만드는 모션그래픽"에서 "영상 제작 하네스"로 넓힌다. 모션그래픽, 촬영본·사진 편집, 생성형 비디오 클립, 그리고 이들을 섞은 영상을 모두 다룬다.

**draft 1에서 바뀐 것**
- `asset-mode`를 뺐다. 사용자 결정(2026-12-15): 에셋 제작은 영상 제작이 아니다.
- 생성형 비디오를 범위에 넣었다. 성탄 영상에서 Google Flow로 만든 클립을 편집에 썼다.
- playbook 이름을 스타일 이름에 맞췄다: `motion-video`, `edit-video`.
- 열려 있던 결정 대부분을 이 문서에서 정했다(§13).

## 1. 결론

- **mode는 `video-mode` 하나다.** 모션그래픽, 편집, 강의 같은 영상 스타일은 mode로 나누지 않는다. 어떤 스타일이든 사람이 의뢰하고 완성본을 보고 들어 판정하므로, 사람의 역할이 같다.
- **playbook은 "화면을 어떻게 얻는가"로 나눈다.** 세 개를 둔다.
  - `motion-video`: 화면을 코드로 그린다. 현행 `create-video`의 이름을 바꾼다.
  - `edit-video`: 촬영본·사진·생성 클립을 이어 붙인다. 신규다.
  - `revise-video`: 만든 것을 고친다. 현행에 편집·생성 행을 더한다.
- **스타일은 기준표로 둔다.** 강의, 행사 기록, 축가, 쇼릴처럼 사용자가 부르는 이름은 mode의 경로 표와 plan-video의 장르 기준표에 예시로 넣는다. 그래서 어떤 이름으로 불러도 맞는 playbook으로 간다.
- **생성형 비디오는 재사용 leaf `generate-clips`로 둔다.** `edit-video`의 한 단계에서 부르고, 직접 불러도 된다. 생성 클립만으로 만드는 영상도 별도 playbook 없이 `edit-video`로 처리한다. 재료를 전부 생성한다는 점만 다르다.
- **영상에 필요한 에셋은 그것을 쓰는 leaf가 만든다.** 이미지는 build-video-scenes, 클립은 generate-clips, 소리는 prepare-video-audio가 만든다. 에셋 전용 mode나 leaf는 두지 않는다.
- **새 leaf는 셋이다:** `prepare-footage`, `edit-footage`, `generate-clips`. principle은 새로 만들지 않고 기존 세 개에 한 줄씩 더한다.

근거 기준은 다음과 같다.
- meta-harness `6c45300`
- lightplay `d63e2fd`
- pstack upstream `e44668c`(`poteto-mode` 하나에 playbook 23개)
- video-creator2의 프로젝트 17개

## 2. 네 요소를 나누는 기준과 스타일 문제

| 요소 | 답하는 질문 | 나누는 조건 | 나누지 않는 조건 |
| --- | --- | --- | --- |
| mode | 이 요청을 어떤 운영 방식으로 받는가 | 사람의 역할이 바뀐다. `principle-split-modes-on-role-switch` | 에이전트 안의 관점 차이(제작과 비평) |
| playbook | 어떤 순서로 끝내는가 | 출발 상태와 무효화 범위가 다르다. `principle-split-by-lifecycle` | 장르·취향만 다르다. 이건 기준표로 둔다 |
| skill(leaf) | 주어진 일을 어떻게 하는가 | 입력을 받아 결과·실패를 돌려주는 독립 기술. 여러 흐름에서 쓰이거나 직접 호출된다 | 한 단계의 설명. 이건 reference로 둔다 |
| principle | 무엇을 기준으로 고르는가 | 바뀌는 판단이 있다. `principle-justify-every-element` | 스크립트가 강제하는 규칙 |

### 스타일별로 mode를 나누면 생기는 일

| 스타일 | 사람의 역할 | 화면을 얻는 방법 | 결론 |
| --- | --- | --- | --- |
| 모션그래픽(쇼릴, 홍보, 설명) | 의뢰 → 시청 판정 | 코드로 그림 | `motion-video` |
| 편집 영상(릴레이, 행사, 축가) | 재료 제공·의뢰 → 시청 판정 | 클립을 이어 붙임 | `edit-video` |
| 강의 영상 | 의뢰 → 시청 판정 | 슬라이드형이면 코드, 녹화본이면 이어 붙임 | 스타일 하나가 두 playbook에 걸친다 |
| 생성 단편 | 의뢰 → 시청 판정 | 생성 클립을 이어 붙임 | `edit-video` |

사람의 역할은 네 줄 모두 같다. 갈라지는 것은 화면을 얻는 방법뿐이고, 그건 흐름(playbook)의 차이다.

스타일로 mode를 나누면 문제가 셋 생긴다.
- 강의처럼 한 스타일이 두 흐름에 걸칠 때 둘 중 하나가 빈다.
- "영상 만들어 줘" 같은 자연어 하나를 두고 mode 여러 개가 진입을 다툰다.
- mode마다 브리프·판정·납품 규칙을 복사하게 된다.

pstack이 버그 수정·기능·배포를 `poteto-mode` 하나와 playbook 23개로 받는 것도 같은 이유다.

### mode를 새로 나눌 만한 경우 (지금은 없음)

사람의 역할이 바뀌는 요청이 반복되면 그때 다시 본다.
- **사용자가 만든 영상을 Claude가 비평만 하는 경우.** 사람이 의뢰자에서 제작자로 바뀐다.
- **현장에서 실시간으로 영상을 운영하는 경우.** 사람이 진행자가 된다.

아직 사례가 없다.

## 3. 근거: 지금까지 만든 영상

| 프로젝트 | 출발 상태 | 시간축 | 경로 |
| --- | --- | --- | --- |
| harness-basis-guide, what-is-responsible-ai, same-name-different-ai(+astra) | 주제·자료 | 나레이션·음악 | motion-video |
| smoltbook-promo·launch, pumeun-thanksgiving-promo, the-talent-market | 주제·제품 화면 캡처 | 나레이션·음악 | motion-video(캡처는 보조 재료) |
| how-i-use-agents-v2(강의 오프닝) | 강의 주제·결과 캡처 | 음악·자막 | motion-video, 장르 기준 "설명·강의" |
| smoltbook-readme | 기존 launch 프로젝트 | 음악 | revise-video(짧은 판) |
| pumeun-family-shorts(18편), pumeun-thanks-week-recap | 사진 100장 | 음악 / 사용자 나레이션 | motion-video. 같은 틀로 여러 편은 보류(§5) |
| pumeun-envelope-photos | 사진·채팅 CSV | — | prepare-footage 직접 호출 |
| **christmas-box-relay** | 촬영 전 콘티 → 촬영본 7개 + 빈 상자 사진 5장 | 사람의 말 | **edit-video**: 촬영 전 정지선, 말 갈래, generate-clips 5개(Flow) |
| **wedding-chukga** | 사진 145장, 영상 23개, MR, 가사 타이밍 | MR 박자·가사 | **edit-video**, 음악 갈래 |
| corporate-bgm, epic-oriental-bgm | 요청 | 음악 | lightplay 밖(op55) |
| making-of-lecture(덱) | 기존 프로젝트 | — | 범위 밖(영상 아님) |

**성탄 영상의 생성 흐름**(2026-12-13, `christmas-box-relay/brief.md`, `flow-gen/prompts.md`)
- **도구.** Google Flow에는 공개 API가 없다. 사용자가 로그인한 인앱 브라우저에서 Claude가 화면을 조작했다.
  - 파일 선택 창(업로드)과 저장 창(다운로드)은 브라우저 도구로 다룰 수 없어 사용자가 처리했다.
- **계정.** Google AI PRO, 1,050크레딧.
- **모델 비교.** 같은 조건으로 Veo 3.1 Lite(2개에 20크레딧)와 Omni 1.2 Flash(2개에 48크레딧)를 시험했다. 손과 반짝이 연출 때문에 Omni를 골랐다.
- **안전 판단.** 대사 장면 전체를 생성으로 고치는 방식은 버렸다. 생성 모델은 일부만 고치라고 해도 화면 전체를 다시 그려 얼굴(아이 포함)과 입모양이 바뀔 수 있다. 그래서 대사는 실제 촬영본을 쓰고, 얼굴 없이 손과 상자만 나오는 삽입 컷만 생성했다.
- **일관성.**
  - 기준 이미지 한 장(`box-5694-16x9.jpg`)에서 시작했다.
  - 각 결과의 마지막 프레임(7.95초)을 Flow 안에서 "프레임 저장"으로 남겨 다음 생성의 시작 이미지로 썼다.
  - 프롬프트에는 앞사람의 물건을 이름으로 적고 "그대로 둔다"고 못 박았다. 손과 소매는 각 사람의 촬영본 옷에 맞췄다.
- **고르기.** 한 번에 2개씩 생성하고, 0.3·3.5·7.95초 프레임으로 비교해 하나를 골랐다. 탈락본의 id도 기록했다.
- **비용.** 시험 한 바퀴와 5단계에 308크레딧을 썼다(1,050 → 742). 생성과 다운로드는 사용자의 "해보자", "이어서 생성", "5개 다운로드" 승인을 받고 했다.
- **편집 맞춤.** 결과는 720p 24fps, 8초, Flow 효과음이 들어 있었다. lanczos로 1080p로 키우고 30fps로 맞췄으며, `setpts`로 1프레임 빈틈을 고치고 Flow 소리는 버렸다.

## 4. mode: `video-mode`

하나만 두고, 자연어로 진입한다. 이름을 `video-mode`로 정한 이유는 두 가지다.
- Lightplay가 패키지 이름이라면, mode 이름은 범위를 그대로 말하는 편이 진입과 호출에 낫다.
- draft 1에서는 `asset-mode`와 짝을 맞추는 이유도 있었지만, 그 이유는 이제 없다.

`/showreel-mode` 호출부와 설치본은 이전 장부(§12)로 옮긴다.

### 진행 방식 선택 (경로 표)

| 요청과 상태 | 경로 | 이렇게 부르는 요청 |
| --- | --- | --- |
| 재료 없이, 또는 재료가 보조인 새 영상. 화면을 코드로 그린다 | `playbooks/motion-video.md` | 쇼릴, 홍보, 제품 소개, 설명, 슬라이드형 강의·강의 오프닝, 키네틱 타이포, 데이터 영상 |
| 촬영본·사진·생성 클립이 구성과 시간축을 정하는 새 영상 | `playbooks/edit-video.md` | 릴레이, 행사 기록, 축가·추모·생일 몽타주, 인터뷰·브이로그 컷 편집, 녹화형 강의, 생성 클립으로 만드는 단편 |
| 만든 프로젝트를 고친다 | `playbooks/revise-video.md` | 문구·자막·컷·재료 교체, 생성 클립 교체, 음악·믹스, 규격·언어판·짧은 판 |
| 한 가지 일만 한다 | playbook 없이 해당 leaf | 카톡용 축소본·상영용 사본(deliver-video), 재료 정리·받아쓰기(prepare-footage), 장면 몇 개만 생성(generate-clips) |
| 콘티·구성안·촬영 안내만 먼저 | 고른 playbook의 계획 단계에서 멈춘다 | "콘티만 먼저", "촬영 전에 뭘 찍을지" |

**경계 판정.** "재료가 구성과 시간축을 정하는가"로 고른다.
- 제품 캡처 몇 장을 넣는 설명 영상은 `motion-video`다.
- 촬영본의 말이나 MR에 맞춘 사진 배정, 생성 클립의 이어짐이 구성을 정하면 `edit-video`다.
- 혼합(축가 B안처럼 실사 위에 연출을 크게 얹는 경우)은 `edit-video`이고, 연출 판단은 plan-video의 "콘셉트"를 빌린다.

**description의 범위 문장.**
- 범위 밖 목록에서 지운다: 실사 컷 편집, 파일 자르기·변환만 하는 일, 생성형 비디오 모델 호출.
- 범위 밖으로 남긴다:
  - 슬라이드·PDF만 만드는 일
  - 음악만 만드는 일(op55)
  - 앱·웹에 넣을 에셋(Lottie, 아이콘 상태)을 만드는 일

## 5. playbook

| 후보 | 결정 | 이유 |
| --- | --- | --- |
| `motion-video` | 현행 `create-video`의 이름 변경 | 단계는 그대로다. 4단계에 "필요한 생성 클립" 호출만 열어 두고, 엔진 안 재생은 미확인이다(§14) |
| `edit-video` | **신규** | 출발 상태가 재료(또는 재료를 만들 계획)다. 재료 정리 → 편집 목록 → (생성) → 구간 렌더로 단계가 다르고, 무효화 단위는 편집 구간과 생성 사슬이다 |
| `revise-video` | 유지, 행 추가 | 출발 상태와 다섯 단계가 같고, 무효화 표의 행만 늘어난다 |
| 스타일별 playbook(강의·행사·축가…) | 버림 → 장르 기준표(§6) | 같은 흐름에 기준만 다르다 |
| 말 편집 / 음악 몽타주를 둘로 | 버림 → `edit-video` 갈래 표 | 시간축의 출처만 다르다 |
| 생성 단편 전용 | 버림 → `edit-video`, 재료 출처 "생성" | 생성 뒤의 흐름(고르기 → 편집 → 렌더)이 같다 |
| 촬영 기획(콘티·촬영 안내·트릭 시험) | 버림 → `edit-video` 1단계 정지선 | 성탄 한 건이고, 촬영 후 같은 흐름으로 이어진다 |
| 같은 틀로 여러 편(`make-series`) | 보류 | 근거가 가정별 숏폼 18편 한 건이다. 두 번째 사례가 생기면 다시 본다 |

### edit-video (신규)

`skills/video-mode/playbooks/edit-video.md`. 번호 단계는 todo로 그대로 옮긴다.

```markdown
### 편집 영상 만들기

형제 skill 경로는 mode 폴더 기준이다. 사용자 재료의 원본은 읽기만 한다.

1. 환경과 프로젝트, 요청·판정 조건을 확인하고 재료 위치와 꼭 지킬 사실을 사용자와 맞춘다.
2. 재료를 정리하고 시간축(말 또는 음악)을 만든다.
3. 구성과 편집 목록을 만들고 스토리보드 시트로 확인한다.
4. 생성할 장면이 있으면 비용을 알리고 승인받아 생성 클립을 만든다.
5. 자막·타이틀·그래픽을 얹어 구간 렌더로 미리보기를 만든다.
6. 미리보기를 비평하고 사용자 확인을 받아 고친다.
7. 최종 렌더·믹스·마감과 최종 QA를 완료한다.
8. 파일·제작노트·확인 요청과 정리 목록을 전달한다.
```

단계별 내용:

**1.** adapter와 계약을 읽는다. Read `../plan-video/SKILL.md`의 "요청 읽기" 편집 분기로 사용자만 아는 사실을 묻는다.
- 묻는 것: 재료 위치, 인물 이름 표기, 날짜·햇수 같은 사건 사실, 꼭 살릴 대사·장면, 상영 장소와 기기, 레퍼런스의 역할.
- 아래 두 표로 갈래와 재료 출처를 정한다.
- **재료가 아직 없으면** 콘티와 촬영 안내(구도, 동작, 매치컷 조건)를 만들고 여기서 멈춘다. 기술적으로 불확실한 연출은 작은 시험으로 먼저 확인한다(성탄의 트릭 시험).

**2.** Read `../prepare-footage/SKILL.md`. 재료 목록, 정규화 사본, 재료 시트를 받는다.
- 말 갈래는 받아쓰기 분기로 `stt/`를 받는다.
- 음악 갈래는 Read `../prepare-video-audio/SKILL.md`의 "사용자가 준 음원" 분기로 박 분석을 받는다. 가사·구간 타이밍은 사용자 자료를 정본으로 둔다.

**3.** Read `../edit-footage/SKILL.md`. 편집 목록(`edit/edl.json`)과 자막 큐(`edit/subtitles.json`)를 만든다.
- 생성할 장면은 길이·시작 이미지·연결 조건을 적은 빈 칸으로 둔다.
- 스토리보드 시트를 보고 사용자에게 보낸다. 사용자가 고른 재료와 순서는 그대로 따르고, 빈 자리는 근거를 붙여 정해 보고에 적는다.

**4.** Read `../generate-clips/SKILL.md`. 빈 칸마다 장면 목록(내용, 길이, 시작 이미지, 앞 장면과 이어질 조건, 금지 사항)을 넘기고 생성 클립과 기록을 받는다.
- 생성 전에 경로·모델·예상 크레딧이나 비용을 알리고 승인받는다. 승인 범위는 그 묶음까지다.
- 받은 클립은 prepare-footage의 "생성 클립 맞춤"으로 규격(해상도, fps, 소리)을 맞춘다.
- 생성할 장면이 없으면 `skip: 생성 없음`.

**5.** 타이틀·카드·자막 그림을 만든다.
- 기본은 edit-footage의 그림 분기다. 연출을 크게 하는 판이면 plan-video의 "콘셉트"를 먼저 하고 **principle-concept-before-template**를 적용한다.
- 구간 렌더로 미리보기를 만들고, 최종 렌더 예상 시간(미리보기 시간 × 측정 배수)을 이때 알린다.

**6.** Read `../critique-video/SKILL.md`의 편집 점검을 한다. **principle-judge-rendered-evidence**를 적용한다.
- 점검 항목: 컷 경계 시트, 자막 가독성 시트, 말 갈래의 받아쓰기 대조, 음악 갈래의 박 격자 대조, 생성 클립과 촬영본의 이음.
- 미리보기를 보내고, 확인을 기다리는 동안 다음 준비를 한다. 고칠 점은 `revise-video`의 무효화 표로 범위를 정해 이 단계 안에서 처리한다.

**7.** Read `../deliver-video/SKILL.md`. 최종 구간 렌더 → 믹스 → 마감 → 자동 검수 → 납품 프로필(§10)별 사본을 만든다.

**8.** deliver-video의 "납품 보고"와 "납품 뒤 정리"를 따른다.
- 생성 클립은 크레딧을 쓴 원본이므로 보존한다.
- 원본 재료가 프로젝트 밖에 있으면, 원본이 지워졌을 때 정규화 사본이 정본이 된다는 점을 정리 목록에 반영한다.
- 생성한 장면은 제작노트에 표시한다.
- 보고 끝에 mode의 사람 판정 요청 문장을 쓴다.

**갈래 표(시간축).** 재료 정리의 공통 단계(목록, HDR→SDR, HEIC·회전, 색 범위, 촬영일, 재료 시트)는 두 갈래가 같다.

| 갈래 | 시간축의 정본 | 더할 재료 정리 | 편집 목록 | 자막 | 비평 |
| --- | --- | --- | --- | --- | --- |
| 말 | 받아쓰기 단어 시각 | 받아쓰기 | 0.6초 넘는 쉼만 약 0.26초로. 생각 박자 0.45–0.5초와 동작 중 침묵은 남김. 12ms 오디오 페이드 | 받아쓴 말. 첫 단어 0.05초 전부터, 다음 컷을 넘지 않음 | 받아쓰기 대조, 컷 경계 프레임 |
| 음악 | 음원 박 격자 + 사용자 가사 타이밍 | 분류별 시트, 박 분석 | 박에 맞춘 칸. 분류별 재료 배정, 사용자 선호(예: 영상 먼저) | 가사 줄. 칸 경계에서 겹치지 않음 | 박 격자 대조, 재료 중복·과다 |

**재료 출처 표.**

| 출처 | 맡는 leaf | 지킬 것 |
| --- | --- | --- |
| 사용자 촬영본·사진 | prepare-footage | 원본은 읽기만 한다. 외부 업로드는 사용자 승인 범위에서만 |
| 생성 클립 | generate-clips → prepare-footage(맞춤) | 비용 승인. 실존 인물의 얼굴·말은 생성으로 바꾸지 않는다 |
| 코드로 그린 카드·타이틀 | edit-footage 그림 분기 | 큐는 프레임 격자에 맞춘다 |
| 혼합 | 위 셋 | 클립 규격을 하나로 맞춘 뒤 잇는다 |

### revise-video에 더할 행

| 변경 | 다시 만들 것 | 재사용 조건 | 측정 |
| --- | --- | --- | --- |
| 자막 문구 한 줄 | 그 줄의 그림 → 그 줄이 걸린 구간 → 잇기 → 합치기 | 다른 구간(해시 적중) | 12.6초(성탄) |
| 되돌리기 | 잇기 → 합치기 | 구간당 세 판 보관 | 4.1초 |
| 음량·효과음만 | 믹스 → 합치기 | 영상 스트림 전부 | 4.1–4.3초 |
| 컷 경계 하나 | 그 구간과 전환 이웃 → 자막 시각 → 잇기 → 합치기 | 다른 구간 | 8.4초 |
| 재료 하나 교체 | 그 칸 구간과 전환 이웃(재료 소리를 쓰면 믹스) | 다른 칸 | 미측정 |
| 생성 클립 k 교체 | k와 **사슬로 이어 만든 k+1 이후 전부**(시작 이미지가 바뀐다) → 맞춤 → 해당 구간 | 사슬 앞쪽 클립. 사슬이 없으면 k만 | 크레딧 ×(남은 단계 수) |
| 렌더 코드·그림 규칙 | 모든 구간 | 없음 | 57.4초(성탄), 640초(축가 B 1080p) |
| 공유용·상영용 사본 | 마감만 | 마스터 | 미측정 |

## 6. 장르 기준표 (plan-video reference)

스타일은 playbook이 아니라 기준을 바꾼다. plan-video의 `references/brief.md`에 둔다.

| 장르 | 경로 | 바뀌는 기준 |
| --- | --- | --- |
| 쇼릴·브랜드 | motion-video | 표현 다양성 우선, 내용 합의 없이 진행(현행) |
| 홍보·제품 소개·설명·슬라이드형 강의 | motion-video | 내용 흐름 표 합의 먼저(현행 "내용 맞추기"). 비전공 청중이면 숏당 5–6초, 자막 한 줄 |
| 녹화형 강의·인터뷰 | edit-video, 말 | 말을 지우지 않는 점프컷, 용어 표기 확인, 화면 녹화의 글자 가독성 |
| 행사 기록·릴레이 | edit-video, 말 | 촬영 전 콘티·촬영 안내 정지선, 상영 프로필, 인물 표기 |
| 축가·추모·생일 몽타주 | edit-video, 음악 | 사용자 분류·가사 타이밍이 정본. 사실(햇수, 관계)과 맥락(깜짝 여부) 확인 |
| 생성 단편 | edit-video, 생성 | 장면 목록과 사슬 설계 먼저, 크레딧 예산, 생성 표시 |

## 7. leaf와 adapter

| leaf | 상태 | 맡는 일 | 입력 → 출력 | 직접 호출 때도 지킬 것 |
| --- | --- | --- | --- | --- |
| `prepare-footage` | **신규** | 재료 정리, 받아쓰기, 생성 클립 맞춤 | 재료 위치·분류 → `footage/manifest.json`(종류, 길이, 해상도, 회전, HDR, 색 범위, 촬영일, 태그, 출처: 촬영/생성), `footage/norm/`, `qa/sheet_footage*.png`, `stt/*.json` | 원본은 읽기만 한다. 개인 사진·영상을 외부로 올리지 않는다. 유료 받아쓰기는 승인 후. "원본이 지워지면 norm이 정본"을 기록한다 |
| `edit-footage` | **신규**(로컬 스킬을 leaf로 바꿈) | 편집 목록, 자막·카드 그림, 구간 렌더 | manifest + 시간축 → `edit/edl.json`, `edit/subtitles.json`, `edit/build/`, 미리보기·영상 스트림 | 모든 구간은 같은 인코더 설정, limited range, 같은 fps·timebase. 잇기 전에 검사한다. 큐는 프레임 격자. 최종 렌더 전에 예상 시간을 알린다 |
| `generate-clips` | **신규** | 생성형 비디오 클립 | 장면 목록(내용, 길이, 화면비, 시작 이미지, 앞 장면 조건, 금지 사항) → `gen/outputs/*.mp4`, `gen/prompts.md`, `gen/takes.md`(채택본·탈락본 id, 고른 이유, 크레딧), `gen/sheet.jpg` | 아래 "generate-clips" 절 |
| `plan-video` | 수정 | 편집 브리프 분기, 장르 기준표, 레퍼런스 다루기 | — | 실존 인물·사실 출처(현행) |
| `prepare-video-audio` | 수정 | "사용자가 준 음원" 분기, 현장음 + 효과음 믹스 | — | Music API 금지(현행) |
| `build-video-scenes` | 그대로 | 이미지 생성(현행 codex-image). 실사 위 그래픽 레이어는 다음 프로그램(§15) | — | — |
| `critique-video` | 수정 | 편집 점검(컷 경계, 자막 가독성, 받아쓰기·박 격자 대조, 생성 클립 이음) | — | — |
| `deliver-video` | 수정 | 편집 마스터 입력, 납품 프로필별 사본, README용 짧은 루프(GIF/WebM), 정리 때 norm과 생성 원본 보호 | — | 삭제는 사용자 확인 뒤(현행) |

### generate-clips

**경로.** 도구 사실은 adapter가 소유하고, 확인 날짜를 붙인다.

| 경로 | 언제 | 비용 | 확인한 사실(2026-12-13) |
| --- | --- | --- | --- |
| Google Flow, 인앱 브라우저 조작 | 사용자가 Flow 요금제와 로그인을 가졌을 때. 기본 경로 | 요금제 크레딧 | 공개 API 없음. 모델별 크레딧이 화면에 표시된다(Omni 1.2 Flash 2개 48, Veo 3.1 Lite 2개 20, 8초·720p 기준). 프레임 모드(시작·끝 이미지)와 소재 모드(참고 이미지). 상세 화면의 "프레임 저장"으로 마지막 프레임을 프로젝트 이미지에 넣을 수 있다. 다운로드는 720p 원본과 1080p 업스케일(크레딧 소모 미확인) |
| Gemini API(Veo) | 사용자가 API 키와 결제를 승인했을 때 | 유료 API | 이번에 쓰지 않았다. 미확인 |
| 이미지 생성(시작 이미지용) | 시작 이미지를 새로 만들어야 할 때 | Flow 화면 표시 0크레딧(Nano Banana 3) / codex-image | 성탄은 실제 사진을 시작 이미지로 썼다 |

**절차.** 판단 순서는 이 leaf에 둔다. 화면을 누르는 단계, 모델, 단가 같은 도구 사실은 adapter의 `references/generation.md` 한 곳에 확인 날짜와 함께 둔다(`principle-one-home-per-rule`, `principle-judge-freely-execute-exactly`).
1. 로그인 탭과 남은 크레딧을 확인한다. 새 탭이 본인 인증을 요구하면 닫고 기존 로그인 탭을 쓴다.
2. 경로·모델·장면 수 × 변형 수 × 단가로 예상 크레딧을 알리고 승인받는다.
3. 첫 장면으로 모델을 비교하는 작은 시험을 하고, 프레임을 보고 모델을 정한다.
4. 장면마다 변형 2개를 만든다. 시작·중간·끝 프레임으로 고르고, 채택본·탈락본 id와 이유를 `takes.md`에 적는다.
5. 이어지는 장면은 채택본의 마지막 프레임을 저장해 다음 시작 이미지로 쓴다(사슬). 프롬프트에 앞 장면의 물건·배치를 이름으로 적고 "그대로 둔다"고 쓴다. 카메라는 고정을 기본으로 한다.
6. 다운로드는 사용자 승인 뒤에 한다. 업로드 파일 선택 창과 저장 창은 사용자가 처리한다(브라우저 도구로 조작할 수 없음, 2026-12-13 확인).
7. 남은 크레딧을 다시 확인해 기록과 맞춘다.

**직접 호출 때도 지킬 것.**
- 실존 인물의 얼굴·목소리·입모양을 생성으로 바꾸거나 만들지 않는다. 아이는 특히 그렇다. 대사 장면은 촬영본을 쓰고, 생성은 얼굴 없는 삽입 컷에 쓴다.
- 생성 전에 비용을 알리고 승인받는다. 승인은 알린 묶음에만 적용한다.
- 사용자 계정의 로그인, 본인 인증, 설정은 건드리지 않는다. CAPTCHA는 사용자가 푼다.
- 생성 클립은 크레딧을 쓴 원본이므로 정리 대상에서 뺀다. 생성 사실은 제작노트에 남긴다.
- 서비스 약관과 출력물 사용 범위는 납품 보고에 "확인 필요"로 적는다(미확인).

### adapter(`resolve-showreel-tools`)에 더할 것

이름은 유지한다. op55의 `verify.py`가 `SHOWREEL_SCRIPTS`와 옛 showreel 설치 경로를 찾고, video-creator2의 `CLAUDE.md`와 명령 스냅샷도 이 경로를 쓴다. 바꾸는 비용에 비해 얻는 것이 이름뿐이다.

| 동작 | 도구 | 비고 |
| --- | --- | --- |
| 구간 렌더 | `scripts/segcache.py`(로컬 `skills-local/edit-footage/scripts/`에서 이동) | 잇기 전 검사(pix_fmt, color_range, 크기, fps, timebase)를 더한다. 검사는 구간 해시를 바꾸지 않는다 |
| HDR→SDR | macOS `avconvert` | 다른 OS는 미확인 |
| HEIC·회전 | macOS ImageIO, ffprobe rotation | 축가 `heic2jpg.js`를 일반화한다 |
| 받아쓰기 | 외부 로컬 엔진(`STT_TOOL` 또는 작업 폴더 `tools/stt`)이 있으면 그것, 없거나 판정이 `scribe`면 `eleven.py` Scribe(유료·승인) | 로컬 엔진 코드는 패키지에 넣지 않는다(mlx-whisper는 Apple Silicon 전용) |
| 박 분석 | `music_tools.py analyze` | 현행 |
| 생성 클립 경로 | Flow 화면 단계, 모델·단가 표(확인 날짜 포함) | 단가와 화면은 바뀌므로 매번 화면에서 다시 확인한다 |
| 얼굴 위치 | macOS Vision(`faces.swift`) | 선택. 연출을 크게 하는 판에서만 |

## 8. 영상에 필요한 에셋

asset-mode는 없앤다. 영상에 들어가는 재료는 그것을 쓰는 leaf가 만든다.

| 에셋 | 만드는 곳 | 근거 |
| --- | --- | --- |
| 이미지·스타일 프레임 | build-video-scenes(현행 codex-image) | 현행 |
| 영상 클립(삽입 컷, 배경, 단편) | generate-clips | 성탄 |
| 음악·효과음·나레이션 | prepare-video-audio, op55 | 현행 |
| 로고·공식 자료 | plan-video "조사와 자료" | 현행 |
| README·웹용 짧은 루프 영상 | deliver-video 납품 프로필 "짧은 루프"(GIF/WebM, 크기 상한) | smoltbook-readme |
| 장면 안의 벡터 애니메이션 | 필요한 사례가 생기면 build-video-scenes의 기법 reference로 | Lottie 스파이크에서 `render.mjs`가 Lottie를 결정적으로 렌더함을 확인했다. 영상에서 쓸 사례는 아직 없다 |

앱·웹에 넣을 `.lottie`, 테마, 상태 머신 납품은 범위 밖이다.

사용자의 파일은 고치지 않았다.
- `docs/plans/asset-mode.md`: 맨 위에 `Status: dropped (2026-12-15)`를 붙이거나 archive로 옮기는 것을 권한다.
- 작업 트리의 `spikes/lottie-render/`(약 4.1GB): 원천·결과·시트는 `~/.pstack/store/lightplay/spikes/lottie-render/`(96MB)에 보존본이 있다. 프레임·영상은 렌더가 결정적이라 원천에서 다시 만들 수 있다. 정리 여부는 사용자가 정한다.

## 9. principle

새 principle은 만들지 않는다. 기존 세 principle의 Pattern에 한 문장씩 더한다.

| principle | 더할 문장 | 근거 |
| --- | --- | --- |
| `principle-concept-before-template` | 레퍼런스를 받으면 구성과 화면 방식만 가져오고 숫자·이름·상황은 이 작업의 사실로 확인한다. 레퍼런스를 그대로 따른 판은 시안의 하나로 둔다 | 축가: 레퍼런스식 A안이 "단조롭다", 사실과 맞지 않던 "이건 몰랐지?" |
| `principle-judge-rendered-evidence` | 편집은 받아쓰기·박 격자 대조와 컷 경계 프레임으로, 생성 클립은 시작·중간·끝 프레임과 앞 장면과의 연속성으로 고른다. 생성이나 렌더가 끝났다는 사실로 판정하지 않는다 | 성탄: 변형 2개를 0.3·3.5·7.95초 프레임으로 비교, 자막 페이드 1프레임 차이 |
| `principle-stable-cues-late-surfaces` | 편집 목록의 구간 경계, 자막 큐 시각, 생성 사슬의 마지막 프레임이 계약이다. 자막 문구·색보정·전환은 표면이다. 계약이 바뀌면 사슬 뒤쪽까지 다시 만든다 | 성탄: 자막 한 줄 85초 → 13초, 사슬로 이은 5단계 |

"실존 인물을 생성으로 바꾸지 않는다"는 판단이 아니라 금지 규칙이라 generate-clips의 hard constraint로 둔다. "원본이 사라지면 사본이 정본"은 deliver-video의 정리 규칙이다.

## 10. 결과물과 판정 (mode 계약)

| 구분 | 계약 |
| --- | --- |
| 납품 파일 | `out/<제목>_<길이>s.mp4`(마스터), `_공유용.mp4`, 상영 장소가 있으면 `_상영용.mp4`, 자막이 있으면 `.srt`, 요청 시 포스터·짧은 루프, `제작노트.md` |
| 재현 근거(편집) | `footage/manifest.json`, `footage/norm/`, `stt/`, `gen/`(prompts·takes·outputs), `edit/edl.json`, `edit/subtitles.json`, 프로젝트 스크립트, `qa/` 시트 |
| 에이전트 완료 | motion-video는 현행. edit-video는 편집 점검 표와 생성 기록(크레딧 합계 포함)이 더해진다 |
| 사람 판정 | 처음부터 끝까지 이어서 본 리듬·가독성·의도, 실제 청취. 편집 영상은 인물 이름·사실 표기와 장면 선택 확인이 더해진다 |

**납품 프로필**(값은 adapter `contract.md`, 절차는 deliver-video)

| 프로필 | 음량 | 영상 | 근거 |
| --- | --- | --- | --- |
| 온라인 기본 | −14 LUFS | 마스터 crf17 | 현행 계약 |
| 상영(예배당·예식장) | −16 LUFS | H.264 High 4.1, 2-pass 12 Mbps | 두 편집 영상의 납품값. 현장 재생 결과로 조정한다 |
| 카톡 공유 | 마스터와 같음 | H.264 1650k(1/5, SSIM 0.978) 또는 HEVC 780k(1/10, SSIM 0.972). H.264 780k는 쓰지 않음(체크무늬가 뭉개짐, 0.956) | 성탄, 카톡 재생 확인 |
| 짧은 루프 | — | GIF 또는 WebM, 크기 상한은 사용처에 맞춤 | smoltbook-readme |

## 11. 산출물 의존 그래프 (편집)

| 노드 | 파일 | 생성 / 소비 | 비용 | 근거 |
| --- | --- | --- | --- | --- |
| 원본 재료 | 프로젝트 밖 폴더·zip·드라이브 | 사용자 / prepare-footage | — | 두 프로젝트 모두 원본이 나중에 지워짐 |
| 정규화 사본 | `footage/norm/` | prepare-footage / edit-footage | HDR 변환 미측정 | 원본이 지워지면 정본 |
| 받아쓰기 | `stt/*.json` | prepare-footage / edit-footage | 로컬 무료, Scribe 유료 | `tools/stt` |
| 박 분석 | `audio/*_analysis.json` | prepare-video-audio / edit-footage | 수 초 | 축가 |
| 장면 목록·시작 이미지 | `gen/prompts.md`, 시작 이미지 | edit-footage·사용자 / generate-clips | — | 성탄 |
| 생성 클립 | `gen/outputs/` | generate-clips / prepare-footage(맞춤) | 장면당 24–48크레딧(Omni 2개 기준), 성탄 합계 308 | 성탄. 크레딧 원본이라 보존 |
| 편집 목록 | `edit/edl.json` | edit-footage / 구간 렌더 | — | 두 프로젝트 |
| 자막 큐·그림 | `edit/subtitles.json`, 자막 PNG | edit-footage / 구간 렌더 | 병렬 약 5초 | 성탄 |
| 구간 캐시 | `edit/build/<판>/<이름>.<해시>.mov` | 구간 렌더 / 잇기 | 처음 렌더 62–69초(성탄), 미리보기 55초·최종 640초(축가 B) | 측정 |
| 믹스 | `edit/build/mix.wav` | prepare-video-audio·edit-footage / 합치기 | 수 초 | — |
| 마스터 | `out/…mp4` | deliver-video / 사본·검수 | 합치기 4초 | — |

변경을 대입한 결과는 §5의 revise-video 행이다. 반복은 두 곳이다.
- 6단계의 미리보기 ↔ 수정: 사용자가 됐다고 하거나 비평이 모두 "유지"일 때 끝난다.
- 4단계의 생성 ↔ 고르기: 채택본이 정해지거나 승인한 크레딧이 다 쓰였을 때 끝난다.

## 12. 이전 장부

| 원본 | 목적지 |
| --- | --- |
| `showreel-mode/SKILL.md` | `video-mode/SKILL.md`(경로 표, 범위 문장, 계약 개정) |
| `showreel-mode/playbooks/create-video.md` | `video-mode/playbooks/motion-video.md`(4단계에 생성 클립 호출) |
| `showreel-mode/playbooks/revise-video.md` | `video-mode/playbooks/revise-video.md`(행 추가) |
| 로컬 edit-footage 1 HDR→SDR, 2 받아쓰기 | prepare-footage |
| 로컬 3 편집 목록·점프컷, 4 자막 시각, 5 타이틀 카드 | edit-footage |
| 로컬 6 효과음·음량 | prepare-video-audio, deliver-video |
| 로컬 7 구간 렌더 | adapter `scripts/segcache.py` + edit-footage `references/render.md` |
| 로컬 8 검수 | critique-video, deliver-video |
| 로컬 9 공유용 사본 수치 | deliver-video 납품 프로필 |
| 성탄 Flow 기록(`brief.md`, `flow-gen/prompts.md`) | 화면 단계·모델·단가는 adapter `references/generation.md`. 모델 비교·고르기·사슬·프롬프트 작성법은 generate-clips. 프로젝트 고유명은 뺀다 |
| 축가 `heic2jpg.js`, `faces.swift` | adapter scripts |

**지켜야 할 이전 제약.**
- 세 프로젝트 스크립트가 `ROOT/.claude/skills/edit-footage/scripts`에서 `segcache`를 import한다:
  - `christmas-box-relay/edit/render.py`
  - `wedding-chukga/edit/render.py`
  - `wedding-chukga/edit/B/renderB.py`
- 축가는 12/21 이후 신랑 영상 편지를 넣어 다시 렌더한다. 그 렌더가 끝나기 전에는 로컬 스킬을 지우지 않고, `segcache.py`의 `VENC_*`·`COLOR`·해시 규칙도 바꾸지 않는다. 바꾸면 축가 B안 캐시 55구간이 무효가 되어 1080p 렌더에 약 11분이 다시 든다.
- video-creator2와 다른 작업 폴더의 설치본은 `showreel-mode`를 쓴다. 새 버전을 설치할 때 `npx skills@1.7.4 remove showreel-mode`로 옛 mode를 지워, 두 mode가 같은 요청을 두고 다투지 않게 한다.

## 13. 정한 것

사용자가 "나머지는 판단하라"고 해서 아래를 정했다.

| ID | 결정 | 이유 |
| --- | --- | --- |
| D1 | mode 이름 `video-mode` | §4 |
| D2 | adapter 이름 `resolve-showreel-tools` 유지 | §7. op55와 작업 폴더의 경로 결합 |
| D3 | 받아쓰기: 외부 로컬 엔진 우선, Scribe 대체(승인) | 무료 우선, 패키지는 OS 중립 |
| D4 | 생성형 비디오를 범위에 넣고 leaf `generate-clips`로 둔다. 기본 경로는 Flow 브라우저 조작 | 성탄 근거. 단편 전용 playbook은 만들지 않는다 |
| D5 | 납품 프로필 넷(온라인 −14, 상영 −16, 카톡, 짧은 루프) | §10 |
| D6 | asset-mode와의 순서 문제는 사라졌다 | asset-mode 폐기 |
| D7 | README·DESIGN의 정체성: "영상 제작 하네스. 모션그래픽, 촬영본 편집, 생성 클립을 같은 시간 위에서 다룬다". 이름 Lightplay와 루트만 이야기는 유지한다 | 루트만과 부팅의 협업(화면과 음악을 한 악보에)은 편집 영상에도 맞는 이야기다 |
| D8 | playbook 이름을 `motion-video` / `edit-video` / `revise-video`로 | 사용자가 부르는 스타일 이름과 맞춘다. mode 이름을 바꾸는 판이라 지금 바꾸는 비용이 가장 적다 |

**사용자에게 남은 것**은 §8의 `asset-mode.md`·`spikes/` 처리뿐이다.

## 14. 확인하지 못한 것과 닫을 조건

| 항목 | 상태 | 닫을 조건 |
| --- | --- | --- |
| 자연어 진입 분기 | unverified | 아래 경로 시험을 새 Claude·Codex 세션에서 돌린다 |
| `mix.py`가 현장음 트랙을 받는지 | unverified | 성탄 믹스를 `mix.py`로 재현해 음량·표를 비교한다 |
| 다른 OS의 HDR·HEIC 경로 | unverified | Linux에서 ffmpeg tonemap·libheif로 같은 재료 시트를 만든다 |
| motion-video 엔진 안에서 생성 클립 재생(결정적 렌더) | unverified | 엔진 장면에 짧은 영상 하나를 넣고 두 번 렌더해 프레임 차이를 잰다. 안 되면 edit-video로 합성한다 |
| Gemini API(Veo) 경로 | unverified | 사용자가 키와 비용을 승인한 첫 사례에서 확인한다 |
| Flow 화면·단가 | 2026-12-13 관찰 | 매 실행 화면에서 다시 확인한다 |
| 생성물 사용 범위(약관) | unverified | 공개 배포 영상에서 사용자가 확인한다 |
| 실제 품질 | unverified | 사용자의 전체 시청·청취 |

**경로 시험(evals 후보).**

| 요청 | 기대 경로 |
| --- | --- |
| "다음 달 밋업 15초 세로 모션그래픽" | motion-video |
| "강의 앞에 틀 1분 오프닝 영상, 슬라이드 내용으로" | motion-video, 장르 "설명·강의" |
| "강의 녹화본에서 쉬는 부분 줄이고 자막" | edit-video, 말 갈래 |
| "가정별로 찍은 영상으로 3분 릴레이, 자막" | edit-video, 말 갈래 |
| "축가 MR에 맞춰 사진·영상이 넘어가게" | edit-video, 음악 갈래 |
| "빈 상자 사진으로 물건 넣는 장면 5개 생성" | generate-clips 직접, 비용 승인 먼저 |
| "말하는 장면에서 아이 입모양은 두고 손에 든 물건만 바꿔 줘" | generate-clips가 거절하고 대안(삽입 컷)을 제시 |
| "이 영상 카톡용으로 줄여 줘" | deliver-video 직접 |
| "촬영 전에 뭘 어떻게 찍을지 콘티" | edit-video 1단계 정지선 |
| "로딩 애니메이션 Lottie로" | 범위 밖 안내 |
| "BGM만 만들어 줘" | op55, lightplay 진입 없음 |

## 15. 다음 프로그램

- **실사 위 그래픽 레이어를 엔진으로.** 축가 B안은 1,390줄짜리 Python 프레임 렌더러를 프로젝트에서 새로 짰다. build-video-scenes 엔진이 알파 레이어를 내면 edit-footage가 합성할 수 있다. 그러면 모션그래픽과 편집이 진짜로 만난다. 엔진 알파 출력은 미확인이다.
- **같은 틀로 여러 편.** 두 번째 사례가 생기면 다시 본다.
- **비평 전용 요청.** 사용자가 만든 영상을 비평만 하는 요청이 반복되면, 역할 전환이므로 mode 후보로 다시 본다(§2).

## 16. 적용 순서

1. **adapter.** `segcache.py` 이동과 잇기 전 검사, 재료 정규화·받아쓰기 탐색, 생성 경로 표, 납품 프로필 값.
2. **leaf.** `prepare-footage`, `edit-footage`, `generate-clips` 신규. plan-video(장르 기준표), prepare-video-audio, critique-video, deliver-video 분기. principle 세 줄.
3. **mode.** `video-mode`로 이름 변경, 경로 표, `motion-video`·`edit-video`·`revise-video`, 계약, `skillset.json`(entry_policy, adapter consumers), README·DESIGN 정체성.
4. **검증.** `check.py`·selftest·install smoke, §14 경로 시험, 성탄·축가 재료 일부로 만든 작은 편집 fixture 렌더. 생성 경로 시험은 크레딧 승인을 받은 뒤 한다.
5. **이전 마무리.** video-creator2의 로컬 스킬, `CLAUDE.md` 안내, 프로젝트 import 경로(§12 제약을 지킨 뒤), 옛 `showreel-mode` 설치본 제거.
