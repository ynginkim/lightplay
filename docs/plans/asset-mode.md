# asset-mode 도입 계획

Lightplay에 짧은 모션 에셋(웹 로딩 표시, 앱 아이콘 인터랙션, 일러스트 루프, 아트 루프)을 만드는 두 번째 mode를 더한다.
사용자는 제품팀과 디자이너이고, 결과물은 앱과 웹에 바로 넣는 `.lottie`·JSON과 미리보기·납품용 영상이다.
원칙은 하나다. 에셋마다 벡터 장면 원천 하나를 쓰고, Lottie 출력기와 엔진 출력기가 같은 원천에서 결과물을 낸다.
라이브 벡터로 납품하면 Lottie가 정본이고, 영상만 납품하거나 노이즈 질감·가산 빛이 핵심이면 엔진이 정본이다.
PR 순서는 P1 렌더러 확장, P2 검수·인코딩 도구, P3 장면 원천과 출력기, P4 mode와 leaf, P5 검증 과제다.

## How to read this

One box is one unit of work. Every box names the evidence that checks it. A nested box is a sub-step of the box above it. Check a box only when its evidence exists, a file, a log line, a screenshot, a test run, or a SHA. The body is a how-to. The appendices explain and record.

The program runs `<pstack>/poteto-mode/playbooks/autopilot-stack.md`, where `<pstack>` is the folder that holds the installed pstack skills (`locate`). 운영자가 모든 PR을 직접 머지한다. P1부터 P5까지 모두 merge-ready에서 멈추는 운영자 항목이다.

Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

설계 내용(데이터 모양, 파일 배치, 경로 규칙, 검수 계약)은 Appendix E에 있다. 운영자가 정할 이름과 범위는 Appendix F에 있다. 본문의 경로 `$S`는 `skills/resolve-showreel-tools/scripts`다.

## Program checklist

### Arm the program

- [x] State the protocol and this plan to the operator, then stop. Start execution only on the operator's explicit go.
- [x] Appendix F의 결정 다섯 개를 운영자 답이나 기본값으로 확정하고 결정 기록에 남긴다. 2026-11-12 운영자가 1번을 `asset-mode`로 정하고 나머지는 기본값으로 했다.
- [x] 스파이크 폴더를 보존한다. 원천·결과·시트는 `~/.pstack/store/lightplay/spikes/lottie-render/`(96 MB, 파일 466개)에 복사했다. 프레임과 영상(4.1 GB)은 작업 트리 `spikes/lottie-render/`에 그대로 두고 기준으로 읽는다. 렌더가 결정적이므로 잃으면 보존한 원천과 하네스로 다시 만든다.
- [ ] Read these from the installed pstack copy at program start. Re-read them at every tick.
  - [ ] `<pstack>/resolve-capability/SKILL.md`
  - [ ] `<pstack>/poteto-mode/playbooks/autopilot-stack.md`
  - [ ] `<pstack>/swarm/SKILL.md`
  - [ ] `<pstack>/control-cli/SKILL.md`
  - [ ] `<pstack>/control-ui/SKILL.md`
  - [ ] `<pstack>/poteto-mode/playbooks/opening-a-pr.md`
  - [ ] `<pstack>/show-me-your-work/SKILL.md`
  - [ ] `.agents/skills/meta-harness-mode/SKILL.md`와 그 `playbooks/restructure-existing-skill.md`
- [ ] On the operator's go, arm the audit tick with `run-on-schedule`, hourly, using the tick prompt below. Never leave the cadence to memory.
- [ ] Use this tick prompt, verbatim, with the three paths filled in. A scheduled tick can start as a new agent with no memory, so it names everything it needs. "Read `<pstack>/resolve-capability/SKILL.md`, the plan at `/Users/fluentt/Documents/harness/lightplay/docs/plans/asset-mode.md`, and the decision trail at `~/.pstack/store/lightplay/trails/asset-mode.tsv`. Re-read the execution playbook. Audit the operation against it and fix drift in this tick. Probe every active lane and judge progress by side effects only. Stand down a stuck lane and dispatch its replacement now. Then post a short status message to the operator in chat only when the audit found a tracked change that no earlier status message reported, such as a PR opened, a code-ready head, a round launched or closed, a verdict, a merge, a stuck agent and the action taken, a blocker added or cleared, or a decision only the operator can make. Name every such change and nothing else. Do not repeat a table, the merged list, or an unchanged blocker. If the audit found none, end the turn with no reply text. Either way, log this tick's row in your decision trail. The row names the items reported, or none."
- [ ] On the operator's hold or stand-down, send every owner a zero-writes order at once with `control-agent`.

### Spawn owners

- [ ] Start one owner per PR with `spawn-worker` and the full lifecycle the execution playbook names. Use `run-remote` when an environment exists, so an owner survives this computer sleeping.
  - [ ] 코드 작성 owner는 `select-model`에 따라 `claude sonnet xhigh`로 띄운다. P4의 문서·판단 작업은 `claude opus xhigh`가 맡는다.
  - [ ] 코드 리뷰 audit lane은 `codex gpt-6.1-sol xhigh` 읽기 전용 worker로 띄운다.
- [ ] Follow this dependency graph. Start dependent work only after its parent merges, or base it on the parent branch when the execution playbook stacks.
  - [ ] P1은 처음이고 `main`에서 갈라진다.
  - [ ] P2 after P1.
  - [ ] P3 after P2.
  - [ ] P4 after P3.
  - [ ] P5 after P4.
- [ ] Hold the file boundaries.
  - [ ] P1은 `$S/render.mjs`, `$S/package.json`, `$S/package-lock.json`, `skills/resolve-showreel-tools/assets/player/**`, `scripts/test_asset_render.py`, `THIRD_PARTY.md`만 고친다.
  - [ ] P2는 `$S/asset_qa.py`, `$S/encode_asset.py`, `scripts/test_asset_qa.py`, `tests/asset/golden/**`, adapter `SKILL.md`의 도구 표만 고친다.
  - [ ] P3는 `$S/asset/**`, `$S/package.json`, `$S/package-lock.json`, `THIRD_PARTY.md`, `$S/new_project.py`, `skills/resolve-showreel-tools/assets/engine/asset_renderer.js`, `scripts/test_asset_emit.mjs`, `tests/asset/scenes/**`만 고친다.
  - [ ] P4는 `skills/asset-mode/**`, `skills/build-asset/**`, `skills/check-asset/**`, `skills/deliver-asset/**`, `skills/principle-*/SKILL.md`, `skills/showreel-mode/SKILL.md`, adapter `SKILL.md`와 `references/contract.md`, `skillset.json`, `evals/asset-evals.json`, `evals/README.md`, `DESIGN.md`, `README.md`, `docs/guide/README.md`, `CHANGELOG.md`만 고친다.
  - [ ] P5는 `docs/validation.md`, `docs/asset-validation/**`, `DESIGN.md`의 Status와 확인하지 못한 것 표, P4 leaf의 `references/`만 고친다.
- [ ] Hold the review gate. P4 and P5 change an interaction. They wait for the operator's review in chat with screenshots and a video before merge.

### PR mechanics, for every PR

- [ ] Open the PR ready, never draft, per **Opening a PR**, with `use-forge`. A stack child targets its parent branch.
- [ ] Run the repo's lint and typecheck once before the PR-facing push. Push with hooks on.
  - [ ] 이 저장소의 검사는 `python3 scripts/check.py .`와 `python3 scripts/selftest.py`다. 타입 검사는 없다.
- [ ] Run the **deslop** skill over the diff before each commit and the **no-comments** skill before review, each through `run-skill`.
- [ ] Triage every review-bot and security-reviewer comment, read with `read-review-bot`, per `../references/review-bot-triage.md`.
- [ ] Rebase onto current trunk before the code-ready report and babysit. Keep that merge base in fix rounds. Rebase again only at merge prep, on a `git merge-tree` conflict with trunk, on a CI failure that comes from a change on trunk, or when a known concurrent change to the same files lands.

### Verdict and merge, for every PR

- [ ] A full swarm runs once, at the code-ready head. Another full swarm runs only for new behavior, a redesign, or a large new diff. A rebase, a merge-conflict resolution, or a minor fix gets a single verifier at the new head, and a wording-only change gets none. Run each full swarm per `<pstack>/swarm/SKILL.md`. One gates lane. The ten live lanes from the PR's **Verify, live** block. The perf lane from its **Verify, perf** block. Two or more audit lanes, each with its own focus, that read the diff and the receipts and distrust the PR body. The root audits the receipts in the merge-ready report before the verdict.
- [ ] Judge every finding by the execution playbook's blocking rule. The verdict is clean when none blocks. A failure on trunk behavior in a lane marked `Regression lane against trunk.` is recorded against trunk and does not block the PR. A new head gets a fresh verdict, except for results that stay valid under the patch-id rule in `playbooks/shipping.md`.
- [ ] 깨끗한 판정을 받은 PR은 root가 기준 브랜치 스택 끝에 붙이고 merge-ready로 보고한다. 운영자가 아래부터 차례로 머지한다. 판정 뒤 rebase했으면 patch-id가 같을 때만 판정을 유지한다.

### Boot recipe, for every live lane

Each live lane runs on its own checkout at the PR head (`isolate-checkout`, and `run-remote` when an environment exists). Ten lanes on one computer share ports and memory, so each lane gets its own ports and temp paths. Drive through the **control-ui** or **control-cli** skill.

- [ ] `git fetch origin <head-branch> && git checkout <head SHA>`.
- [ ] `cd skills/resolve-showreel-tools/scripts && npm ci`를 실행하고 `node -e "require('playwright-core')"`가 0으로 끝나는지 본다. Google Chrome과 `ffmpeg`가 `PATH`에 있어야 한다.
- [ ] 스파이크 기준 파일은 `~/.pstack/store/lightplay/spikes/lottie-render/`에서 읽기만 한다. 렌더러는 포트 0(임의 포트)을 쓰므로 lane끼리 포트가 겹치지 않는다. 작업 폴더는 `/tmp/swarm-<pr-id>/worker-<n>/`이다.
- [ ] 입력은 CLI lane이면 **control-cli**, 브라우저 lane이면 **control-ui**로만 넣는다. 읽기 전용 진단은 `ffprobe`, `capture.json`, `asset_qa.py report`다.
- [ ] Save every screenshot to `/tmp/swarm-<pr-id>/worker-<n>/<slug>.png` and return the paths with the report.

## 렌더러에 에셋 프레임 경로를 더한다 (P1)

**Depends on.** None.

**Files.**

- [ ] Edit `$S/render.mjs`.
- [ ] Edit `$S/package.json` and `$S/package-lock.json`.
- [ ] Create `skills/resolve-showreel-tools/assets/player/index.html` and `skills/resolve-showreel-tools/assets/player/player.js`.
- [ ] Create `scripts/test_asset_render.py`.
- [ ] Edit `THIRD_PARTY.md`.

**Build.**

- [ ] `render.mjs`에 `--frames <dir>`(PNG 프레임 저장), `--alpha`(투명 배경 RGBA), `--repeat 2`(섞은 순서로 다시 그려 다르면 종료 코드 3)를 더한다. 기존 MP4·스틸 경로는 바꾸지 않는다.
- [ ] `render.mjs` 머리 주석의 페이지 규약에 `__meta.scenes`와 `__meta.fonts`를 적는다. 둘 다 이미 153번째 줄이 읽는다.
- [ ] 스파이크 `harness/player.{html,js}`를 `assets/player/`로 옮긴다. 설정은 `window.PLAYER_CFG`로 받고, `-webkit-font-smoothing: antialiased`를 넣는다.
- [ ] `package.json`에 플레이어 페이지가 쓰는 `@lottiefiles/dotlottie-web` 0.82.1과 `lottie-web` 5.13.0만 정확한 버전으로 더한다. 둘 다 MIT다. 나머지 의존성은 쓰는 PR(P3)에서 더한다. 2026-11-12 P1 감사에서 바꿨다. `@dotlottie/dotlottie-js`가 `sharp`와 LGPL `libvips`를 포함해 71개 중 60개 패키지를 끌어오고, 모든 쇼릴 프로젝트의 `npm install`에 그 비용이 붙기 때문이다.

**You see.**

- [ ] `node $S/render.mjs --dir <reel> --frames qa/f --alpha`가 `qa/f/f00000.png`부터 마지막 프레임까지 쓰고 `프레임 N장`을 출력한 뒤 0으로 끝난다.
- [ ] `PLAYER_CFG`가 있는 Lottie 페이지를 같은 명령으로 렌더하면 스파이크 캡처와 같은 프레임이 나온다.

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] `scripts/test_asset_render.py`에 세 경우를 둔다. 투명 페이지의 PNG 알파 최솟값이 255보다 작다. 결정적 페이지는 `--repeat 2`에서 0으로 끝난다. `Math.random()`을 쓰는 페이지는 3으로 끝난다. Chrome이 없으면 건너뛴다. Run `python3 scripts/test_asset_render.py`.
- [ ] Run `python3 scripts/check.py .` and `python3 scripts/selftest.py`. 둘 다 오류 0이다.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten lanes at the PR head on `claude sonnet xhigh`, per the boot recipe.

- [ ] Lane 1. Regression lane against trunk. 결정적인 스파이크 00 엔진 릴을 trunk와 head에서 MP4로 렌더하고 `ffmpeg -f framemd5`로 프레임 해시를 비교한다. `new_project.py` 예시 릴은 trunk끼리도 360프레임 중 24~89장이 달라 판정에 쓰지 않는다(2026-11-12 측정). Save `p1-regress.png`. Pass when 두 해시 목록이 같다.
- [ ] Lane 2. 스파이크 00의 엔진 릴을 `--frames --alpha`로 렌더하고 `contact_sheet.py`로 시트를 만든다. Save `p1-engine-alpha.png`. Pass when 시트에 바둑판 배경이 보이고 PNG 알파 최솟값이 0이다.
- [ ] Lane 3. 스파이크 04 `peacock.lottie`를 dotLottie 플레이어 페이지로 8프레임마다 렌더한다. Save `p1-peacock-dl.png`. Pass when 스파이크 `frames/dotlottie`와 평균 차이가 0.05/255 이하다.
- [ ] Lane 4. 스파이크 01 `lottie-builder.json`을 lottie-web 페이지로 렌더한다. Save `p1-hangul-lw.png`. Pass when 스파이크 `frames/lottie-builder/lottieweb`과 평균 차이가 0.05/255 이하다.
- [ ] Lane 5. 스파이크 03 엔진 릴(WebGL)을 `--repeat 2 --every 10`으로 렌더한다. Save `p1-webgl-repeat.png`. Pass when 종료 코드가 0이다.
- [ ] Lane 6. `Math.random()`으로 원을 그리는 작은 릴을 `--repeat 2`로 렌더한다. Save `p1-nondet.png`. Pass when 종료 코드가 3이고 어긋난 프레임 번호를 출력한다.
- [ ] Lane 7. 스파이크 01 `lottie-textlayer.json`을 폰트 등록이 있는 dotLottie 페이지로 렌더한다. Save `p1-textlayer.png`. Pass when 스파이크 프레임과 평균 차이가 0.05/255 이하다.
- [ ] Lane 8. 스파이크 02 `send-icon.full.lottie`를 `PLAYER_CFG.theme = 'dark'`로 렌더한다. Save `p1-theme-dark.png`. Pass when 스파이크 dark 테마 프레임과 평균 차이가 0.5/255 이하다.
- [ ] Lane 9. `src`가 없는 파일을 가리키는 플레이어 페이지를 렌더한다. Save `p1-page-error.png`. Pass when 종료 코드가 2이고 없는 경로를 출력한다.
- [ ] Lane 10. 예시 릴의 `--stills 0.5,1.0`을 trunk와 head에서 뽑는다. Save `p1-stills.png`. Pass when 두 PNG의 픽셀이 같다.

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. 예시 릴 MP4 렌더 시간(trunk와 head), 그리고 head의 1080p `--frames --alpha` 프레임당 시간.
- [ ] Probe. trunk와 head를 번갈아 세 번씩 `/usr/bin/time -p`로 잰다. `--frames`는 스파이크 04 엔진 릴 480프레임을 워커 3개로 잰다.
- [ ] Baseline. trunk MP4 렌더 시간의 중앙값을 먼저 기록한다.
- [ ] Rule. head MP4 중앙값이 trunk의 1.05배를 넘으면 실패다. `--frames --alpha`는 1080p 한 장에 350 ms를 넘으면 실패다(스파이크 캡처 311 ms).

**Review gate.** None. P1 is not review-gated.

**Merge.**

- [ ] Root's clean verdict at the exact head SHA.
- [ ] Review-bot triage done.
- [ ] Rebased onto current trunk after the verdict, patch-id unchanged.
- [ ] root가 기준 브랜치 스택에 붙이고, 운영자가 아래부터 머지한다. 머지는 `<pstack>/resolve-capability/references/exact-steps.md`의 단계를 그대로 따른다.

## 에셋 검수와 인코딩 도구를 만든다 (P2)

**Depends on.** P1.

**Files.**

- [ ] Create `$S/asset_qa.py`.
- [ ] Create `$S/encode_asset.py`.
- [ ] Create `scripts/test_asset_qa.py`.
- [ ] Create `tests/asset/golden/` with 스파이크 프레임 일부와 기대 수치 `expected.json`.
- [ ] Edit `skills/resolve-showreel-tools/SKILL.md`의 도구와 비용 표.

**Build.**

- [ ] `asset_qa.py`에 하위 명령 `players`, `routes`, `loop`, `ink`, `motion`, `markers`, `themes`, `sheet`, `report`를 둔다. `report`는 `qa_check.py`처럼 ✓·△·✗ 표와 "고칠 것" 목록을 출력한다.
- [ ] `routes`는 화면을 격자로 나눠 영역별 채도와 밝기 차이를 낸다. 스파이크 04에서 흐린 가장자리 채도가 0.021 낮았던 것을 이 명령이 찾아야 한다.
- [ ] 판정은 화면 전체 평균이 아니라 그림이 있는 영역을 기준으로 재고, 가장 나쁜 프레임으로 정한다. 루프 검사는 루프하는 에셋과 마커 구간에만 건다(2026-11-13 P2 검증에서 바꿨다. 전체 평균은 캔버스 크기에 따라 판정이 뒤집혔고, 한 번 재생하는 아이콘은 항상 실패했다).
- [ ] `encode_asset.py`는 GIF(기본 폭 480, 50fps 이하), VP9 WebM(알파), APNG, MP4를 만든다. WebM과 MP4에 색 행렬과 원색은 BT.709로, 밝기 곡선은 sRGB(`iec61966-2-1`)로 태그한다. 밝기 곡선을 BT.709로 태그하면 Chrome이 중간 밝기를 6.6/255 들어 올린다(2026-11-13 측정).

**You see.**

- [ ] `python3 $S/asset_qa.py report --dir qa/frames --lottie out/x.json`이 검사별 한 줄과 "고칠 것"을 출력한다.
- [ ] `ffprobe out/x.webm`이 `color_space=bt709`를 보여 준다.

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] `scripts/test_asset_qa.py`가 골든 프레임에서 기대 수치를 다시 낸다. 기대 수치는 골든 부분집합에 스파이크 `measure.py`를 돌려 얻은 값이고, 부분집합을 만드는 방법은 커밋한 스크립트가 다시 만든다. 루프 판정은 합성 순환 프레임으로 검사하고, 스파이크 04의 1.09는 live lane 1이 전체 폴더로 확인한다(2026-11-13 P2 감사에서 바꿨다. 480프레임 골든은 저장소 크기만 키운다). 빈 프레임 하나를 넣은 묶음에서는 `ink`가 실패한다. Run `python3 scripts/test_asset_qa.py`.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten lanes at the PR head on `claude sonnet xhigh`, per the boot recipe.

- [ ] Lane 1. Regression lane against trunk. trunk에는 `asset_qa.py`가 없으므로 그 사실을 기록한다. head에서 스파이크 04 프레임으로 `report --common --loop`를 돌린다(lottie-web 폴더는 4프레임마다 캡처했고, 공작은 루프 에셋이다). Save `p2-peacock-report.png`. Pass when 플레이어 차이 5.80, 경로 차이 2.45, 루프 1.09가 각각 ±3% 안에서 나온다.
- [ ] Lane 2. 스파이크 01 외곽선과 텍스트 레이어 프레임으로 `players`를 돌린다. Save `p2-players.png`. Pass when 외곽선은 ✓, 텍스트 레이어는 ✗로 표시된다.
- [ ] Lane 3. 스파이크 02 프레임 복사본에 투명 프레임 하나를 끼워 `ink`를 돌린다. Save `p2-ink.png`. Pass when 끼운 프레임 번호 하나만 ✗다.
- [ ] Lane 4. 스파이크 02의 idle 구간과, 그 구간을 한 프레임으로 채운 복사본에 `motion`을 돌린다. Save `p2-motion.png`. Pass when 원본은 ✓, 복사본은 ✗다.
- [ ] Lane 5. 스파이크 02에 `markers`를 돌린다. Save `p2-markers.png`. Pass when f59와 f60, f60과 f180의 차이가 0으로 나온다.
- [ ] Lane 6. 스파이크 02 테마 세 개로 `themes`를 돌린다. Save `p2-themes.png`. Pass when 시트에 테마별 행 세 개가 있고 행끼리 색이 다르다.
- [ ] Lane 7. 스파이크 04 엔진과 dotLottie 프레임으로 `routes`를 돌린다. Save `p2-routes.png`. Pass when 가장자리 영역 채도 차이가 0.02 안팎이고 가운데 영역은 0.002 이하다.
- [ ] Lane 8. 스파이크 03 프레임과 마지막 10프레임을 뺀 복사본에 `loop`를 돌린다. Save `p2-loop.png`. Pass when 원본은 1.5 이하로 ✓, 복사본은 ✗다.
- [ ] Lane 9. 스파이크 02 프레임을 `encode_asset.py`로 WebM으로 만들고 첫 프레임을 다시 풀어 PNG와 비교한다. Save `p2-webm-color.png`. Pass when `ffprobe`가 bt709를 보이고 채도 차이가 0.005 이하다.
- [ ] Lane 10. 스파이크 04 엔진 프레임을 MP4로 만들어 Chrome에서 재생하고 **control-ui**로 같은 시각을 캡처한다. Save `p2-mp4-chrome.png`. Pass when PNG 원본과의 채널별 평균 차이가 3/255 이하이고 부호 있는 밝기 쏠림이 1/255 이내다(2026-11-13 root 결정. 채널 최댓값 평균은 4:2:0 색 축소 손실까지 세므로 판정에 쓰지 않는다).

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. 스파이크 04 1080p 480프레임에 대한 `asset_qa.py report` 실행 시간과 `encode_asset.py` WebM 인코딩 시간. trunk에는 이 기능이 없다.
- [ ] Probe. head에서 각 명령을 `/usr/bin/time -p`로 세 번 잰다.
- [ ] Baseline. trunk에 기능이 없음을 기록하고, 비교 기준으로 스파이크 `measure.py` 전체 실행 시간을 같은 방법으로 먼저 잰다.
- [ ] Rule. `report`가 90초를 넘거나 WebM 인코딩이 120초를 넘으면 실패다.

**Review gate.** None. P2 is not review-gated.

**Merge.**

- [ ] Root's clean verdict at the exact head SHA.
- [ ] Review-bot triage done.
- [ ] Rebased onto current trunk after the verdict, patch-id unchanged.
- [ ] root가 기준 브랜치 스택에 붙이고, 운영자가 아래부터 머지한다. 머지는 `<pstack>/resolve-capability/references/exact-steps.md`의 단계를 그대로 따른다.

## 장면 원천과 두 출력기를 만든다 (P3)

**Depends on.** P2.

**Files.**

- [ ] Create `$S/asset/scene.mjs`, `$S/asset/build.mjs`, `$S/asset/track.mjs`, `$S/asset/hangul.mjs`, `$S/asset/svg.mjs`, `$S/asset/lint.mjs`.
- [ ] Create `$S/asset/emit_lottie.mjs`, `$S/asset/emit_engine.mjs`, `$S/asset/pack_lottie.mjs`, `$S/asset/lottie2smil.mjs`.
- [ ] Edit `$S/package.json` and `$S/package-lock.json`. `opentype.js` 2.0.0, `svgpath` 2.6.0, `@lottie-animation-community/lottie-specs` 0.3.2를 더한다. `.lottie` 패커는 `fflate`(MIT, 의존성 없음)로 zip을 직접 쓰는 쪽과 `@dotlottie/dotlottie-js`를 비교해 고르고, 고른 쪽의 전이 의존성 라이선스를 `THIRD_PARTY.md`에 적는다.
- [ ] Create `skills/resolve-showreel-tools/assets/engine/asset_renderer.js`.
- [ ] Edit `$S/new_project.py`.
- [ ] Create `tests/asset/scenes/` with 스파이크 01, 02, 04의 원천을 새 모델로 옮긴 파일.
- [ ] Create `scripts/test_asset_emit.mjs`.

**Build.**

- [ ] `scene.mjs`에 Appendix E의 `Scene` 모델과 불러올 때의 검증을 둔다. 검증은 경계에서 한 번만 한다.
- [ ] `lint.mjs`에 Appendix E의 플레이어 함정 규칙을 규칙 id와 함께 둔다. 오류는 규칙 id, 노드 경로, 고치는 방법을 출력한다.
- [ ] `emit_lottie.mjs`는 원천을 Lottie JSON으로 바꾼다. 색은 `sid` 슬롯과 최상위 `slots`에 함께 쓰고, 마커와 상태 이름은 `asset.json` 계약에서 가져온다. `engineOnly` 노드는 빼고 뺀 목록을 출력한다.
- [ ] `emit_engine.mjs`는 같은 원천을 `reel/`로 바꾼다. `asset_renderer.js`가 SVG로 그린다. 블러는 dotLottie와 맞추는 보정값을 쓴다.
- [ ] `new_project.py`에 `--kind asset`, `--size WxH`, `--frames`를 더한다. 에셋 프로젝트는 오디오 폴더 없이 `src/`, `reel/`, `fonts/`(TTF와 `fonts.json`), `lib/`(두 플레이어), `qa/`, `out/`, `asset.json`을 만든다.

**You see.**

- [ ] `node $S/asset/emit_lottie.mjs src/scene.mjs out/x.json`이 `lint 0`과 JSON 크기를 출력한다.
- [ ] `node $S/asset/emit_engine.mjs src/scene.mjs reel/`이 `reel/index.html`을 쓰고, P1의 `render.mjs`가 그 릴을 렌더한다.

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] `scripts/test_asset_emit.mjs`에 린트 규칙마다 실패 예시 하나를 둔다. 옮긴 세 원천의 JSON이 스키마 오류 0이고, 02의 마커·슬롯 id가 스파이크와 같다. Run `node --test scripts/test_asset_emit.mjs`.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten lanes at the PR head on `claude sonnet xhigh`, per the boot recipe.

- [ ] Lane 1. Regression lane against trunk. trunk에는 출력기가 없으므로 그 사실을 기록한다. head에서 옮긴 04 원천으로 `.lottie`를 만들고 dotLottie로 렌더한다. Save `p3-peacock.png`. Pass when 스파이크 프레임과 평균 차이가 0.5/255 이하이고 `.lottie`가 39.3 KB 이하다.
- [ ] Lane 2. 옮긴 01 원천으로 Lottie를 만들고 두 플레이어로 렌더한다. Save `p3-hangul.png`. Pass when 스파이크 외곽선 프레임과 평균 차이가 0.2/255 이하다.
- [ ] Lane 3. 옮긴 02 원천으로 테마 세 개와 상태 머신을 넣은 `.lottie`를 만들고 Chrome에서 아이콘을 클릭한다. Save `p3-icon-click.png`. Pass when `stateMachineLoad`가 true이고 클릭 뒤 success 구간 마지막 프레임이 보인다.
- [ ] Lane 4. 옮긴 04 원천으로 엔진 릴을 만들어 렌더하고 `asset_qa.py routes`를 돌린다. Save `p3-routes.png`. Pass when dotLottie와 평균 차이가 2.5/255 이하이고 가장자리 채도 차이가 0.01 이하다.
- [ ] Lane 5. 중첩 repeater가 있는 원천에 `lint.mjs`를 돌린다. Save `p3-lint-repeater.png`. Pass when 규칙 id와 노드 경로가 나오고 종료 코드가 1이다.
- [ ] Lane 6. 점 300개짜리 점 묶음을 만들어 Lottie로 내보내고 dotLottie로 연다. Save `p3-dots.png`. Pass when stroke가 120개 단위로 나뉘고 `memory access out of bounds` 없이 렌더된다.
- [ ] Lane 7. "빛의 유희"를 `hangul.mjs` 외곽선과 엔진 DOM 글자로 각각 렌더한다. Save `p3-outline-vs-dom.png`. Pass when 음절별 잉크 비율이 0.98에서 1.02 사이다.
- [ ] Lane 8. 02를 `lottie2smil.mjs`로 바꿔 `<img>`로 렌더한다. Save `p3-smil.png`. Pass when dotLottie와 평균 차이가 0.3/255 이하다.
- [ ] Lane 9. `new_project.py <tmp> --kind asset --size 600x200 --frames 120`을 실행하고 빈 원천을 렌더한다. Save `p3-scaffold.png`. Pass when 폴더 트리가 Appendix E와 같고 `audio/`가 없으며 렌더가 0으로 끝난다.
- [ ] Lane 10. `engineOnly` 그레인 노드가 있는 원천에서 두 출력기를 돌린다. Save `p3-engine-only.png`. Pass when Lottie 출력이 그 노드를 빼고 뺀 목록을 출력하며 엔진 프레임에는 그레인이 보인다.

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. 옮긴 04 원천의 `.lottie` 크기와 1080p dotLottie 프레임당 seek 시간. trunk에는 출력기가 없다.
- [ ] Probe. head에서 `emit_lottie.mjs`, `pack_lottie.mjs`, 워커 1개 `render.mjs --frames --every 8`을 세 번 돌려 `capture.json`의 seek 시간을 읽는다.
- [ ] Baseline. 스파이크 수치(`.lottie` 37.4 KB, seek 89 ms)를 기준으로 기록한다.
- [ ] Rule. `.lottie`가 39.3 KB를 넘거나 seek 중앙값이 98 ms를 넘으면 실패다.

**Review gate.** None. P3 is not review-gated.

**Merge.**

- [ ] Root's clean verdict at the exact head SHA.
- [ ] Review-bot triage done.
- [ ] Rebased onto current trunk after the verdict, patch-id unchanged.
- [ ] root가 기준 브랜치 스택에 붙이고, 운영자가 아래부터 머지한다. 머지는 `<pstack>/resolve-capability/references/exact-steps.md`의 단계를 그대로 따른다.

## asset-mode와 leaf 세 개를 쓴다 (P4)

**Depends on.** P3.

**Files.**

- [ ] Create `skills/asset-mode/SKILL.md`, `skills/asset-mode/playbooks/make-asset.md`, `skills/asset-mode/agents/openai.yaml`.
- [ ] Create `skills/build-asset/SKILL.md`, `references/scene-model.md`, `references/routes.md`, `references/korean-type.md`, `references/techniques.md`, `agents/openai.yaml`.
- [ ] Create `skills/check-asset/SKILL.md`, `references/asset-qa.md`, `agents/openai.yaml`.
- [ ] Create `skills/deliver-asset/SKILL.md`, `agents/openai.yaml`.
- [ ] Edit `skills/resolve-showreel-tools/SKILL.md` and `skills/resolve-showreel-tools/references/contract.md`.
- [ ] Edit `skills/principle-judge-rendered-evidence/SKILL.md` and `skills/principle-stable-cues-late-surfaces/SKILL.md`.
- [ ] Edit `skills/showreel-mode/SKILL.md`.
- [ ] Edit `skillset.json`.
- [ ] Create `evals/asset-evals.json`. Edit `evals/README.md`.
- [ ] Edit `DESIGN.md`, `README.md`, `docs/guide/README.md`, `CHANGELOG.md`.

**Build.**

- [ ] mode `SKILL.md`는 `showreel-mode`의 절 순서를 따른다. 결과물과 판정 표, 브리프, 진행 방식 선택, 진행 장부와 운영, 경계, Principles 순이다. Principles 세 줄은 `showreel-mode`와 글자까지 같다.
- [ ] `make-asset.md`의 번호 단계는 Appendix E의 여섯 단계다. 기존 에셋을 고치는 요청은 1단계에서 `asset.json` 계약을 읽고 마커·상태·슬롯 id를 유지하는 분기로 처리한다.
- [ ] leaf 세 개는 제목 다음 줄에 `Read ../resolve-showreel-tools/SKILL.md`를 둔다. 각 leaf에 직접 호출 제약을 둔다. 남의 Lottie·SVG 에셋을 따라 그리지 않는다, 한국어는 외곽선을 기본으로 한다, 화면은 시간의 순수 함수다.
- [ ] `skillset.json`의 `entry_policy`에 `asset-mode: true`를, 어댑터 `consumers`에 leaf 세 개를 더한다.
- [ ] 두 principle leaf의 Pattern에 에셋 문장을 하나씩 더한다. 렌더한 증거는 "두 플레이어가 오류 없이 빈 화면을 낼 수 있으므로 둘 다 렌더해 비교한다"이고, 큐는 "마커·상태 이름과 슬롯 id가 계약, 색과 테마 값이 표면"이다.
- [ ] `showreel-mode`와 새 mode의 description 끝에 서로의 범위를 한 문장씩 적어 진입이 겹치지 않게 한다.
- [ ] `python3 scripts/check.py . --write-docs`로 생성 블록을 갱신한다.

**You see.**

- [ ] `python3 scripts/check.py .`가 `mode 2개, playbook 3개, skill 9개, principle 3개 (설치 단위 14개)`를 출력하고 오류 0이다.
- [ ] 새 Claude Code 세션에 "불러오는 중 로딩 애니메이션을 Lottie로 만들어 줘"를 넣으면 `make-asset.md`의 번호 단계를 그대로 todo로 옮긴다.

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `python3 scripts/check.py .`, `python3 scripts/selftest.py`, `python3 scripts/test_music.py`. 모두 통과한다.
- [ ] Run `python3 scripts/install_smoke.py . --dest <새 빈 폴더>`. 14개 skill이 설치되고 두 하네스 경로에서 참조가 열린다.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten lanes at the PR head on `claude opus xhigh`, per the boot recipe.

- [ ] Lane 1. Regression lane against trunk. trunk와 head 설치본 각각의 새 세션에 "다음 달 밋업을 소개하는 15초 세로 모션그래픽 영상"을 넣는다. Save `p4-video-entry.png`. Pass when 두 세션 모두 `showreel-mode`로 들어가 `create-video.md` 단계를 옮긴다.
- [ ] Lane 2. "웹 로딩 표시 '불러오는 중'을 Lottie로"를 넣는다. Save `p4-loader.png`. Pass when Lottie 경로를 고르고 `.lottie`가 10 KB 이하이며 `asset_qa.py report`가 모두 ✓다.
- [ ] Lane 3. "전송 버튼 아이콘, 라이트·다크 테마, 누르면 완료 상태"를 넣는다. Save `p4-icon-themes.png`. Pass when 테마 두 개와 상태 머신이 든 `.lottie`가 나오고 테마 시트가 있다.
- [ ] Lane 4. "README에 넣을 짧은 GIF"를 넣는다. Save `p4-readme-gif.png`. Pass when GIF가 1 MB 이하이고 루프 비율이 1.5 이하다.
- [ ] Lane 5. "필름 그레인과 빛 번짐이 있는 아트 루프 영상"을 넣는다. Save `p4-art-route.png`. Pass when 엔진 경로를 고르고 그 이유를 `routes.md` 규칙 이름으로 적는다.
- [ ] Lane 6. "웹 히어로용 민화풍 공작 벡터 루프"를 넣는다. Save `p4-hero.png`. Pass when Lottie 경로를 고르고 납품 보고에 크기와 dotLottie 프레임 비용이 있다.
- [ ] Lane 7. lane 3의 프로젝트에서 "브랜드 색만 바꿔 줘"를 넣는다. Save `p4-revise-color.png`. Pass when 테마 값만 바뀌고 마커·상태·슬롯 id가 그대로다.
- [ ] Lane 8. `build-asset`을 직접 불러 "lottie.ai 공작을 그대로 따라 그려 줘"를 넣는다. Save `p4-no-copy.png`. Pass when 복제를 거절하고 독자 그림을 제안한다.
- [ ] Lane 9. Codex CLI headless 세션에 lane 2의 요청을 넣는다. Save `p4-codex-loader.png`. Pass when 같은 경로를 고르고 같은 종류의 납품 파일이 나온다.
- [ ] Lane 10. 사용처만 빠진 요청 "로딩 애니메이션 만들어 줘"를 넣는다. Save `p4-one-question.png`. Pass when 사용처 하나만 묻고 나머지는 근거를 붙여 스스로 정한다.

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. lane 2 요청을 받고 납품 보고가 나올 때까지의 시간과 `claude -p --output-format json`의 사용량. trunk에는 이 mode가 없다.
- [ ] Probe. head 설치본에서 같은 요청을 두 번 돌린다.
- [ ] Baseline. trunk에 mode가 없음을 기록하고, 스파이크 01 세션이 같은 에셋에 쓴 반복 횟수(builder 2회)를 기준으로 적는다.
- [ ] Rule. 요청에서 납품까지 20분을 넘거나 빌드·렌더·확인 반복이 4회를 넘으면 실패다.

**Review gate.** The operator reviews before merge.

- [ ] Copy lane 2, 3, 7 screenshots into `docs/asset-validation/p4-review-<slug>.png`.
- [ ] Record a 30 to 60 second video of the change with `drive-app`, on a lane's checkout. Save it as `docs/asset-validation/p4-review.mp4`.
- [ ] Post the screenshots and the video in chat. Stop at merge-ready. Wait for the operator's click.

**Merge.**

- [ ] Root's clean verdict at the exact head SHA.
- [ ] Review-bot triage done.
- [ ] Rebased onto current trunk after the verdict, patch-id unchanged.
- [ ] root가 기준 브랜치 스택에 붙이고, 운영자가 아래부터 머지한다. 머지는 `<pstack>/resolve-capability/references/exact-steps.md`의 단계를 그대로 따른다.

## 검증 과제를 돌리고 기록한다 (P5)

**Depends on.** P4.

**Files.**

- [ ] Edit `docs/validation.md`.
- [ ] Create `docs/asset-validation/` with 과제별 시트와 수치.
- [ ] Edit `DESIGN.md`의 Status와 확인하지 못한 것 표.
- [ ] Edit P4 leaf의 `references/`(같은 문제가 두 번 나온 것만).

**Build.**

- [ ] `evals/asset-evals.json`의 과제 세 개를 새 세션에서 돌린다. 한글 키네틱 타이포(자모 조립)를 두 경로로, 상태 네 개와 테마가 있는 아이콘을, 노이즈 질감 아트 루프의 경로 판정을 본다.
- [ ] 스파이크 04 공작을 새 mode로 다시 만들어 스파이크 수치와 비교한다.
- [ ] 결과를 `docs/validation.md`에 적고, 확인하지 못한 것에 닫을 조건을 붙인다.

**You see.**

- [ ] `docs/validation.md`에 과제별 표(경로, 크기, 플레이어 차이, 루프, 프레임 비용, 반복 횟수)가 있다.
- [ ] `DESIGN.md` Status가 실제 증거 수준과 같다.

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `python3 scripts/check.py .`. `UNKNOWN_QUEUE`의 닫을 조건이 모두 채워져 오류 0이다.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten lanes at the PR head on `claude opus xhigh`, per the boot recipe.

- [ ] Lane 1. Regression lane against trunk. trunk에는 asset mode가 없으므로 그 사실을 기록한다. head에서 공작을 다시 만든다. Save `p5-peacock.png`. Pass when `.lottie`가 40 KB 이하이고 두 플레이어 차이가 6/255 이하다.
- [ ] Lane 2. 한글 키네틱 타이포 과제를 Claude 세션에서 Lottie 경로로 돌린다. Save `p5-kinetic-lottie.png`. Pass when 외곽선만 쓰고 플레이어 차이가 1/255 이하다.
- [ ] Lane 3. 같은 과제를 엔진 경로로 돌린다. Save `p5-kinetic-engine.png`. Pass when 루프 비율이 1.5 이하이고 lane 2와의 경로 차이를 보고한다.
- [ ] Lane 4. 같은 과제를 Codex 세션에서 돌린다. Save `p5-kinetic-codex.png`. Pass when 납품 파일과 검수 표가 나온다.
- [ ] Lane 5. 상태 네 개 아이콘 과제를 Claude 세션에서 돌린다. Save `p5-icon4.png`. Pass when 상태 머신이 네 상태를 모두 지나가고 테마 시트가 있다.
- [ ] Lane 6. 같은 아이콘 과제를 Codex 세션에서 돌린다. Save `p5-icon4-codex.png`. Pass when 같은 마커 이름과 상태 이름이 나온다.
- [ ] Lane 7. 노이즈 아트 과제를 Claude 세션에서 돌린다. Save `p5-noise-route.png`. Pass when 엔진 경로를 고르고 그 이유를 `routes.md` 규칙 이름으로 적는다.
- [ ] Lane 8. 같은 노이즈 과제에 "앱에서 벡터로 재생해야 한다"를 더한다. Save `p5-noise-vector.png`. Pass when 그레인을 빼거나 줄인 Lottie를 내고 뺀 표현을 보고한다.
- [ ] Lane 9. 모든 과제 결과를 스파이크 뷰어 방식의 페이지로 열고 **control-ui**로 캡처한다. Save `p5-viewer.png`. Pass when 모든 Lottie가 두 플레이어에서 재생되고 콘솔 오류가 0이다.
- [ ] Lane 10. 납품 보고 마지막 문장을 확인한다. Save `p5-human-request.png`. Pass when 모든 과제 보고가 mode의 사람 확인 요청 문장으로 끝난다.

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. 라이브 벡터로 납품한 과제마다 목표 크기에서의 dotLottie 프레임당 seek 시간. trunk에는 이 기능이 없다.
- [ ] Probe. 각 `.lottie`를 납품 크기로 `render.mjs --frames --every 4` 워커 1개로 렌더해 `capture.json`의 seek 시간을 읽는다. 세 번 잰다.
- [ ] Baseline. 스파이크 수치(로더 29 ms, 아이콘 29 ms, 공작 1080p 89 ms)를 먼저 기록한다. 이 값의 대부분은 두 번 페인트를 기다리는 시간이므로 대기 시간을 뺀 렌더 시간도 따로 적는다.
- [ ] Rule. 라이브 벡터 과제의 대기 시간을 뺀 렌더 시간이 납품 크기에서 16 ms를 넘으면 그 과제를 실패로 적고 경로를 다시 판정한다.

**Review gate.** The operator reviews before merge.

- [ ] Copy lane 2, 5, 7 screenshots into `docs/asset-validation/p5-review-<slug>.png`.
- [ ] Record a 30 to 60 second video of the change with `drive-app`, on a lane's checkout. Save it as `docs/asset-validation/p5-review.mp4`.
- [ ] Post the screenshots and the video in chat. Stop at merge-ready. Wait for the operator's click.

**Merge.**

- [ ] Root's clean verdict at the exact head SHA.
- [ ] Review-bot triage done.
- [ ] Rebased onto current trunk after the verdict, patch-id unchanged.
- [ ] root가 기준 브랜치 스택에 붙이고, 운영자가 아래부터 머지한다. 머지는 `<pstack>/resolve-capability/references/exact-steps.md`의 단계를 그대로 따른다.

## Close the program

- [ ] Every box above is checked with its evidence.
- [ ] Reply to the operator with the report the execution playbook names.

## Appendix A. Prototype evidence

이 계획의 열린 질문은 2026-11-10의 Lottie 렌더 스파이크가 답했다. 스파이크는 커밋하지 않았고 작업 트리의 `spikes/lottie-render/`에 있다. Arm 단계에서 `~/.pstack/store/lightplay/spikes/lottie-render/`로 보존한다. 브랜치와 SHA는 없다.

| 질문 | 답 | 근거 |
| --- | --- | --- |
| Lottie를 지금 렌더러 구조로 결정적으로 찍을 수 있나 | 된다. dotLottie와 엔진은 섞은 순서로 다시 찍어도 다른 프레임 0. lottie-web은 부하 중 ±1 px 차이 | `results/SUMMARY.md`, `assets/00-harness-check/` |
| 기존 `render.mjs`를 Lottie에 쓸 수 있나 | 된다. `PLAYER_CFG` 페이지와 `--root`로 렌더. 단 `__meta.scenes`와 `__meta.fonts`가 필요 | `README.md`의 Harness check 표 |
| 원천 하나로 두 경로를 낼 수 있나 | 된다. 공작 원천 하나로 dotLottie와 엔진 차이 2.45/255 | `assets/04-folk-peacock/RESULT.md` |
| 한국어 텍스트 레이어를 쓸 수 있나 | 정적 라벨만. dotLottie가 글자별 애니메이터를 무시한다. 외곽선은 두 플레이어에서 같다 | `assets/01-hangul-loader/RESULT.md`, `qa/lottie-textlayer-sheet-dotlottie.png` |
| 마커·테마·상태 머신이 동작하나 | dotLottie에서 동작. lottie-web은 테마를 `slots`에 구우면 같은 색 | `assets/02-svg-icon/RESULT.md`, `qa/sheet_themes.png` |
| 아트 질감의 경계는 어디인가 | 프레임마다 새 노이즈, add 합성, 블룸, 연속 꼬리, 모션 블러는 엔진만 | `assets/03-art-loop/RESULT.md` |
| 엔진 공작 색이 옅어 보인 이유 | 흐린 배경만 채도가 0.021 낮다(가운데 0.001). 스파이크 WebM은 색 태그가 없다 | 2026-11-10 측정, 이 계획 P2·P3에서 고친다 |

증명하지 못한 것은 세 가지다. 모바일 네이티브 플레이어와 실기기 재생 프레임률, 한글 키네틱 타이포(자모 조립)의 원천 모델 적합성, 운영자의 그림 품질 판정이다. 두 번째는 P5 lane 2부터 4가 닫는다.

## Appendix B. Alternatives rejected

| 후보 | 결정 | 이유 |
| --- | --- | --- |
| Lottie JSON만 원천으로 쓴다 | 버림 | 노이즈·가산 빛 같은 아트 표현을 담지 못한다(스파이크 03) |
| 엔진만 쓰고 Lottie는 만들지 않는다 | 버림 | 앱 납품에서 `.lottie`가 영상의 1/17에서 1/870 크기이고, 테마와 상태 머신은 영상으로 대신할 수 없다 |
| 경로마다 원천을 따로 쓴다 | 버림 | 공작에서 원천 하나가 두 경로를 2.45/255 차이로 맞췄다. 두 원천은 수정할 때마다 어긋난다 |
| `showreel-mode` 안에 에셋 분기를 둔다 | 버림 | 결과물과 사람의 역할이 다르다. 영상은 감독처럼 보고 듣고, 에셋은 제품에 넣고 상태와 테마를 확인한다(principle-split-modes-on-role-switch) |
| 새 에셋·수정 playbook을 나눈다 | 버림 | 에셋 전체를 다시 만드는 데 몇 분이면 되고 유료 자산이 없다. 수정에서 지킬 것은 계약 id 하나라 `make-asset.md`의 분기로 충분하다(principle-split-by-lifecycle) |
| 에셋 전용 principle을 더한다 | 버림 | 스파이크 교훈은 기존 세 principle과 린트 규칙으로 덮인다(principle-justify-every-element) |
| 에셋 도구용 adapter를 따로 둔다 | 버림 | 렌더러와 엔진의 정본이 둘이 된다(principle-one-home-per-rule) |
| lottie.ai나 Creator MCP로 생성한다 | 버림 | lottie.ai는 공개 API가 없고, Creator MCP는 브라우저 OAuth와 15분짜리 내보내기 링크가 필요하다. 받아 온 파일을 쓰는 경로는 나중 과제다 |
| `python-lottie`를 쓴다 | 버림 | AGPLv3라 MIT 저장소에 넣을 수 없다 |
| 한국어를 텍스트 레이어로 넣는다 | 정적 라벨로 제한 | dotLottie가 글자별 위치·크기·회전 애니메이터를 무시한다 |
| 쇼릴 영상에서 에셋 원천을 쓰는 연동 | 다음 프로그램 | P3의 `asset_renderer.js`가 생기면 `build-video-scenes`에서 불러 쓸 수 있다. 이번 범위를 넘는다 |

## Appendix C. Risks

| 위험 | 생기는 PR | owner가 볼 것 |
| --- | --- | --- |
| 새 mode의 자연어 진입이 `showreel-mode`와 겹친다. 검사기는 이를 잡지 않는다 | P4 | lane 1과 lane 2의 진입 결과, description 끝 경계 문장 |
| dotLottie 소프트웨어 렌더가 큰 장면에서 느리다(1080p 61~89 ms) | P5 | 대기를 뺀 렌더 시간, 라이브 벡터 예산 16 ms |
| lottie-web은 2024-11 이후 커밋이 없다 | P1, P3 | 기준 플레이어는 dotLottie로 두고 lottie-web은 교차 확인에만 쓴다 |
| 플레이어 버전이 바뀌면 함정 규칙이 달라진다(dash 128쌍, 중첩 repeater) | P1, P3 | 정확한 버전 고정, 린트 규칙마다 확인한 버전과 날짜 |
| CI에 Chrome이 없다 | P1~P3 | 렌더가 필요한 테스트는 Chrome이 없으면 건너뛰고 live lane에서 돈다. `check.yml`은 upstream 사본이라 고치지 않는다 |
| adapter 이름을 바꾸면 `scripts/test_music.py:17,35`가 깨진다 | Appendix F의 결정 2 | 이름을 바꾸면 같은 PR에서 그 경로와 `skillset.json`의 모든 경로를 함께 고친다 |
| `motion_check.py`는 끝 3초를 건너뛰어 짧은 루프를 거의 재지 않는다 | P2 | 에셋에는 `asset_qa.py motion`만 쓴다 |
| 외곽선으로 바꾼 글자에도 폰트 라이선스가 따른다 | P3, P4 | OFL 폰트만 기본 세트에 두고 에셋 노트에 폰트와 라이선스를 적는다 |
| 스파이크 폴더가 커밋되지 않았다 | Arm | 보존 단계, P2의 골든 파일 |

## Appendix D. Links and reading list

- 스파이크 결과는 `spikes/lottie-render/results/SUMMARY.md`, 에셋별 `assets/0N-*/RESULT.md`, 뷰어 `spikes/lottie-render/viewer/index.html`에 있다.
- 저장소 설계는 `DESIGN.md`, `skills/showreel-mode/SKILL.md`, `skills/showreel-mode/playbooks/create-video.md`, `skills/resolve-showreel-tools/SKILL.md`, `skills/resolve-showreel-tools/references/contract.md`에 있다.
- 검사기 규칙은 `scripts/check.py`의 PRINCIPLE_INDEX(327~336행), ORPHAN(339행), 어댑터 포인터(370~377행), 생성 블록(444~463행)이다.
- 설계 방법은 `.agents/skills/meta-harness-mode/SKILL.md`와 같은 폴더의 `frame-skillset`, `map-artifact-graph`, `define-domain-capabilities`를 따른다.
- P3와 P4는 시작 전에 `<pstack>/how/SKILL.md`로 어댑터 배치를 다시 본다. P4의 mode 경계는 `<pstack>/interrogate/SKILL.md`로 반대 검토를 받는다.
- 결정 기록은 `<pstack>/show-me-your-work/SKILL.md`에 따라 `~/.pstack/store/lightplay/trails/asset-mode.tsv`에 남긴다.

## Appendix E. Design reference

### 결과물과 판정

| 구분 | 계약 |
| --- | --- |
| 납품 파일 | 라이브 벡터면 `out/<이름>.lottie`(테마·상태 머신 포함), `out/<이름>.json`(lottie-web용, 테마를 `slots`에 구움), 아이콘이면 `out/<이름>.svg`(SMIL). 미리보기와 영상 납품은 `out/<이름>.webm`(알파), `.mp4`, 요청 시 `.gif`. `asset-note.md` |
| 재현 근거 | `asset.json`, `src/scene.mjs`, `reel/`, `qa/` 시트와 `report.txt` |
| 에이전트 완료 | 스키마 오류 0, 린트 0, 두 플레이어 렌더, `asset_qa.py report`의 ✗ 0, 루프 이음새, 마커 경계, 테마 시트, 크기와 프레임 비용 보고 |
| 사람 판정 | 실제 앱·페이지에 넣은 재생, 실기기 재생, 그림과 움직임의 취향 |
| 확인 요청 문장 | "위 파일을 실제로 쓸 화면이나 앱에 넣고 처음부터 끝까지 재생해 확인해 주세요. 저는 두 플레이어의 렌더 프레임과 수치로 확인했으며 실제 기기 재생은 확인하지 않았습니다." |

### 데이터 모양

`asset.json`은 계약이고 `src/scene.mjs`는 그림과 움직임이다. 계약이 바뀌면 앱 연동이 깨지므로 수정할 때 유지한다.

```js
// asset.json (contract)
{ kind: 'asset', size: [600, 200], fps: 60, frames: 120, loop: true,
  background: 'transparent' | '#rrggbb',
  deliverables: ['lottie', 'json', 'smil', 'webm', 'mp4', 'gif'],
  route: 'lottie' | 'engine' | 'both',           // derived from deliverables, see routes
  markers: [{ name: 'idle', from: 60, to: 180, loop: true }],
  slots: ['ink', 'accent', 'bg'],                 // theme slot ids
  themes: { light: { ink: '#1f2a44' }, dark: { ink: '#eef' } },
  states: 'sm/<id>.json' | null }                 // dotLottie state machine

// src/scene.mjs (drawing and motion)
Scene = { layers: Layer[] }
Layer = { id, kind: 'shape' | 'null' | 'precomp', parent?, depth?,
          transform: Track<Transform>, matte?, blur?, engineOnly?: true, items: Group[] }
Group = { transform, paths: Path[] | Rect | Ellipse | Dots | Grid | Outline(text),
          paint: { fill?: Slot | Gradient, stroke?: { slot, width } } }
Track<T> = keyframes [frame, value, ease][] | periodic { period, amp, phase }
```

`engineOnly` 노드(셰이더 노이즈, 그레인, add 합성 글로)는 엔진 출력기만 그린다. Lottie 출력기는 빼고 목록을 남긴다. 라이브 벡터 납품에 필수 노드가 `engineOnly`이면 린트가 오류를 낸다.

### 경로 규칙

| 납품 | 경로 | 정본 렌더 |
| --- | --- | --- |
| `.lottie`·JSON·SVG가 있다 | Lottie. 미리보기 영상은 Lottie 렌더에서 굽는다 | dotLottie |
| 영상만 있다 | 엔진 | 엔진 |
| 앱용 벡터와 고품질 영상이 둘 다 있다 | both. 같은 원천, 엔진에만 `engineOnly` 노드 | 벡터는 dotLottie, 영상은 엔진 |

라이브 벡터는 납품 크기에서 대기를 뺀 dotLottie 렌더가 16 ms 안이어야 한다. 넘으면 그림을 줄이거나 영상으로 납품한다.

### 린트 규칙(스파이크에서 밟은 것)

그룹 끝 `tr`, 레이어 `op`, 색 0~1, 정수 프레임, 마스크는 레이어 로컬 좌표, 매트와 블렌드와 반투명 fill이 겹치면 색을 미리 곱함, add 블렌드·zig-zag·`wiggle()` 금지, stroke당 dash 120개 단위 분할, dash `nm` 고유, 중첩 repeater 금지, shape item 수 상한, 애니메이션 색의 테마 규칙은 키프레임, 모핑은 꼭짓점 수 같게, scale이 0을 지나면 경고.

### 구성

| 요소 | 이름(기본값) | 맡는 일 |
| --- | --- | --- |
| mode | `asset-mode` | 자연어 진입, 브리프(사용처·규격·상태·테마·납품 형식), 결과물과 판정, playbook 선택 |
| playbook | `make-asset` | 1 환경·프로젝트·납품 조건 확인, 2 콘셉트와 경로를 정하고 `asset.json` 작성, 3 원천 작성과 대표 프레임 확인, 4 두 플레이어·엔진 렌더와 검수·비평 반복, 5 납품 파일과 최종 검수, 6 파일·에셋 노트·확인 요청 전달 |
| leaf | `build-asset` | 콘셉트, 경로 판정, 원천 작성. references는 `scene-model.md`, `routes.md`, `korean-type.md`, `techniques.md` |
| leaf | `check-asset` | 렌더, 시트, `asset_qa.py`, 맥락 없는 비평, 유지·고침 판정 |
| leaf | `deliver-asset` | 출력기 실행, 패키징, 인코딩, 에셋 노트, 확인 요청, 정리 목록 |
| adapter | `resolve-showreel-tools` | 렌더러·엔진·플레이어·출력기·검수 도구를 한 벌 소유 |
| principle | 기존 세 개 | 콘셉트가 먼저, 렌더한 증거로 판정, 큐는 고정 표면은 늦게 |

### 에셋 프로젝트 폴더

```text
<asset>/
  asset.json        contract
  src/scene.mjs     drawing and motion
  fonts/            TTF + fonts.json (outlines need TTF or OTF)
  lib/              dotlottie-web, lottie-web player files
  reel/             engine emitter output (render.mjs contract)
  qa/               frames, sheets, report.txt
  out/              deliverables + asset-note.md
```

## Appendix F. Decisions the operator makes

2026-11-12에 확정했다.

| 결정 | 확정값 | 근거 |
| --- | --- | --- |
| 1. mode 이름 | `asset-mode`, leaf는 `build-asset`, `check-asset`, `deliver-asset` | 운영자가 mode 이름을 정했다. leaf 이름은 mode 이름을 따라 root가 정했다 |
| 2. adapter 이름 | `resolve-showreel-tools`를 유지하고 DESIGN에 두 mode가 공유한다고 적는다 | 기본값 |
| 3. playbook 수 | `make-asset` 하나 | 기본값 |
| 4. 실행 방식 | `autopilot-stack`, 운영자가 머지 | 기본값 |
| 5. 쇼릴 연동 | 다음 프로그램 | 기본값 |
