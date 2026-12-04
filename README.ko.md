# AAPAP — ADB Android Phone Agent Pilot

[English](README.md) · [레시피](docs/recipes.md)

AI 에이전트(또는 터미널의 사람)가 `adb`로 **실제 안드로이드폰을 대신 써 줍니다.** 할 수 있는 일:

- 어떤 앱이든 실행(게임·은행·도구)
- 화면을 글자로 읽고, 이름으로 누르고, 한글로 입력
- 문자·카톡 작성
- 크롬을 페이지 내용까지 조종
- 알림 읽기
- 안 쓰는 앱 정리
- 오래된 영상을 검증 후 외장 디스크로 옮기기
- 앱스 화면을 폴더로 정리

순수 Python 표준 라이브러리만 씁니다. 폰에는 한글 입력용 키보드(선택) 말고 설치할 게 없습니다.

![AAPAP 한눈에 보기](docs/aapap-overview.ko.svg)

## 기능

| 분야 | 방식 | 모듈 |
|---|---|---|
| 앱 실행(게임·은행·도구) | 런처 실행 + 살아있는지 확인 | `everyday.launch` |
| 화면 읽기·누르기·스와이프·입력 | uiautomator 덤프 → 전체일치 정규식 → 탭 | `ui` |
| 문자 보내기 | 받는 번호·내용까지 채움, `send=True`일 때만 전송 | `everyday.sms_draft` |
| 카톡 등 메신저 | 채팅 탭 → 대화방 → 입력, `send=True`일 때만 전송 | `everyday.chat_draft` |
| 인터넷 브라우저 | adb로 크롬 개발자 소켓 연결: 열기·본문 읽기·JS·클릭 | `browser.Browser` |
| 은행 송금 | 받는 사람·금액 입력 후 확인 화면에서 멈춤, **인증은 사람이** | [레시피](docs/recipes.md) |
| 알림 | 앱·제목·본문 목록, 화면 안 건드림 | `everyday.notifications` |
| 안 쓰는 앱 | 마지막 사용일·용량 표, 목록대로 삭제 | `python -m aapap.apps` |
| 영상·사진 옮기기 | 백업 → 크기 대조 → 삭제 → 다시 확인 | `python -m aapap.media` |
| 앱스 폴더 정리 | JSON 계획대로 폴더 생성·채우기(삼성 One UI) | `python -m aapap.folders` |

## 어떤 에이전트로 쓰나

AAPAP는 Python 함수와 CLI 명령 묶음이라, **셸 명령을 실행할 수 있는 에이전트면 다 쓸 수 있습니다.**
에이전트에 [SKILL.md](SKILL.md)를 주고 레포 폴더를 알려주면 됩니다.

| 에이전트 | 연결 방법 |
|---|---|
| **Hermes Agent** (이 레포의 모든 실측에 사용) | 레포 폴더를 `~/.hermes/skills/aapap/`에 복사. "폰으로 ~해줘"라고 하면 `SKILL.md`를 불러 씁니다 |
| **OpenClaw** | OpenClaw 워크스페이스의 skills 폴더에 스킬 폴더로 넣기(루트에 `SKILL.md`) |
| **Claude Code** | `~/.claude/skills/aapap/`(또는 프로젝트의 `.claude/skills/aapap/`)에 복사. `SKILL.md` 머리말을 읽습니다 |
| **Codex CLI** | 프로젝트 옆에 clone하고 `AGENTS.md`에 한 줄 추가: "폰 작업은 ./adb-android-phone-agent-pilot/SKILL.md 를 따른다" |
| 그 밖의 에이전트 | `python3 -m aapap…` / `from aapap.ui import …` 를 실행하라고 지시 |

아래 "검증 환경"의 실측은 모두 **Hermes Agent**로 했습니다. 텔레그램으로 요청하면 에이전트가 Tailscale로
폰을 조종했습니다. 다른 에이전트도 같은 명령을 쓰지만, 폰에서 직접 검증하지는 않았습니다.

## 사용 기록 — Hermes Agent로 실제 폰 쓰기

모든 요청은 채팅으로 Hermes Agent에게 보냈습니다. 실행 경로: 맥미니 → Tailscale → 갤럭시 Z Fold7.

| 요청(요지) | 에이전트가 한 일 | 결과 |
|---|---|---|
| "안 쓰는 앱 목록 줘" | 전체 앱의 마지막 사용일·용량을 분류별로 정리 | 후보 242개 → 주인이 74개 선택 |
| "이거 지워줘" | `pm uninstall --user 0` 후 패키지 목록 재확인 | 74/74 삭제, 약 9GB |
| "오래된 카메라 영상 SSD로 옮겨줘" | 백업 → 크기 대조 → 삭제 → 재확인 | 폰 폴더 비움, 약 28GB 확보 |
| "카테고리별 폴더 만들어줘" | 새 폴더 3개 생성, 계획대로 20개 폴더 채움, 폴더마다 재확인 | 앱 140여 개 정리 |
| "카카오뱅크 이체 돼?" | 실행 → 받는 사람·1원 입력 → 비밀번호 화면에서 멈춤 | 인증은 주인이 직접 |
| "은행 앱 자동화 돼?"(다른 은행) | 실행했으나 디버깅 중이라 앱이 스스로 종료 | 보고만, 우회 안 함 |
| "비밀번호 env에 저장하면 되겠네" | 거절: 평문 PIN + 프롬프트 인젝션 = 돈이 나감 | 사람 인증 방식 유지 |
| 공개 전 점검 | 게임 실행, 크롬 읽기·클릭, 문자 작성·지우기, 알림 | 모두 정상, 전송 없음 |

## 설치

**1. 컴퓨터**(맥·리눅스·윈도): Python 3.9 이상, 안드로이드 플랫폼 도구(`adb`).

```bash
# 맥
brew install android-platform-tools
# 우분투/데비안
sudo apt install adb
# 윈도: developer.android.com 에서 "SDK Platform-Tools" 받아 PATH에 추가

git clone https://github.com/kims6305-bjk/adb-android-phone-agent-pilot
cd adb-android-phone-agent-pilot
python3 test_aapap.py          # 폰 없이 자체 점검 → "all checks passed"
```

**2. 폰**(처음 한 번):
1. 설정 → 휴대전화 정보 → 소프트웨어 정보 → **빌드번호**를 7번 누릅니다(개발자 옵션이 켜짐).
2. 설정 → 개발자 옵션 → **USB 디버깅**을 켭니다. 선 없이 쓰려면 **무선 디버깅**도 켭니다.
3. USB로 연결하고 "USB 디버깅을 허용하시겠습니까?"에서 **허용**을 누릅니다.

**3. 한글 입력(선택):** 오픈소스 ADBKeyboard를 `adb install ADBKeyboard.apk`로 한 번 설치합니다.
입력하는 동안에만 이 키보드로 바꿨다가 원래 키보드로 되돌립니다.

## 연결

```bash
# USB
adb devices                                  # "<시리얼>  device" 가 보이면 OK

# 같은 와이파이: USB 연결 상태에서 한 번 TCP 모드로
adb tcpip 5555
adb connect <폰IP>:5555

# 어디서나: 양쪽에 Tailscale 설치 후 폰의 Tailscale IP로
adb connect 100.x.y.z:5555

export ADB_SERIAL=100.x.y.z:5555            # 윈도: set ADB_SERIAL=...
```
폰을 재부팅하면 TCP 모드가 풀립니다. USB나 무선 디버깅으로 다시 `adb tcpip 5555`를 실행하세요.
맥에서는 adb가 USB에서 멈추는 문제를 피하려고 `ADB_LIBUSB=1`이 자동으로 켜집니다.

## 사용법

```bash
# 지금 화면(글자 + 가운데 좌표)
python3 -c "from aapap.ui import show; show()"

# 기준일 이후 안 쓴 앱(큰 순서)
python3 -m aapap.apps report --since 2026-06-01 --out unused.tsv
# 목록대로 삭제(한 줄에 패키지 하나): 미리보기 → --go
python3 -m aapap.apps uninstall remove.txt
python3 -m aapap.apps uninstall remove.txt --go

# 영상 옮기기: 미리보기 → --go
python3 -m aapap.media DCIM/Camera --dest /Volumes/Backup/phone
python3 -m aapap.media DCIM/Camera --dest /Volumes/Backup/phone --go

# 앱스 폴더 정리({"폴더": ["앱 이름", ...]})
python3 -m aapap.folders examples/plan.json
```

Python이나 에이전트 도구에서:

```python
from aapap.ui import show, tap_text, wait_text, input_text
from aapap.everyday import launch, sms_draft, chat_draft, notifications
from aapap.browser import Browser

launch("com.android.settings"); tap_text(r"^배터리$"); wait_text(r"^배터리$")
sms_draft("01012345678", "조금 늦어요")                     # 작성만, 전송 안 함
chat_draft("com.kakao.talk", r"^채팅 탭$", r"^엄마", "저녁 7시?")  # 작성만
b = Browser(); t = b.open("https://example.com"); print(b.text(t, 200))
```
메신저·은행·게임 흐름은 [docs/recipes.md](docs/recipes.md)에, 에이전트용 절차는 [SKILL.md](SKILL.md)에 있습니다.

## 에이전트 원칙(내장, 유지하세요)

- **비밀번호·PIN·인증번호·카드번호는 입력하지도, 묻지도, 저장하지도 않습니다.** 칸만 채우고 최종 확인
  화면에서 멈춥니다. 인증은 사람이 폰에서 직접 합니다.
- 전송·결제·삭제는 기본이 미리보기나 작성까지입니다. 실제 실행은 명시적으로 허락받았을 때만 합니다(`send=True`, `--go`).
- 행동할 때마다 화면을 다시 읽습니다. 보고하는 건수는 스크립트가 센 숫자가 아니라 다시 읽은 결과입니다.
- 디버깅이 켜져 있으면 실행을 거부하는 은행 앱이 있습니다. 보안 기능이므로 우회하지 않습니다.
- 화면 덤프와 스크린샷은 개인정보입니다. 로컬에만 둡니다.

## 검증 환경

갤럭시 Z Fold7 1대(Android 17, 한국어 One UI), Hermes Agent로 Tailscale 연결해 실행:

| 기능 | 결과 |
|---|---|
| 화면 읽기·탭·한글 입력 | 정상 |
| 게임 실행, 카카오뱅크 실행 | 둘 다 정상(다른 은행 앱 하나는 디버깅 중 종료됨, 의도된 보안) |
| 카카오뱅크 내 계좌 이체 | 비밀번호 화면까지 진행 후 사람에게 넘김 |
| 문자 작성·지우기 | 정상(전송 안 함) |
| 카톡 나와의 채팅 작성 | 정상(직접 검증한 흐름) |
| 크롬 열기·본문 읽기·링크·클릭 | 정상 |
| 알림 | 정상(알림 6건, 앱 5개) |
| 안 쓰는 앱 | 346개를 46초에 분석 |
| 앱 삭제 | 74개, 약 9GB |
| 영상 옮기기 | 카메라 영상 백업·검증 후 약 28GB 확보 |
| 앱 폴더 | 앱 140여 개를 폴더 20개로 정리 |

## 한계

- 네트워크 너머로 화면 읽기 + 누르기 한 번에 0.5~1초가 걸립니다. 양식 입력·일상 작업용이고, 실시간 게임은 안 됩니다.
- 게임처럼 화면을 직접 그리는 앱은 글자가 안 읽힙니다. `screenshot()`에 이미지 매칭이나 비전 모델을 쓰세요.
- `aapap.folders`의 라벨은 한국어 One UI에서만 검증했습니다.
- 사용 기록은 폰이 보관하는 최근 몇 달만 있습니다. "안 씀"은 그 기간 안의 기준입니다.

## 라이선스

소스 공개(오픈소스 아님). 깃허브 포크는 허용합니다. 외부 복제·재게시·AI 학습 수집·재구현(클린룸 포함)은
금지합니다. [LICENSE](LICENSE), [NOTICE](NOTICE)를 보세요.

© 2026 kims6305-bjk
