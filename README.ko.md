# AAPAP — ADB Android Phone Agent Pilot

[English](README.md)

AI 에이전트(또는 터미널의 사람)가 `adb`로 실제 안드로이드폰을 조종하게 해 줍니다.
화면을 글자로 읽고, 이름으로 누르고, 안 쓰는 앱을 정리하고, 오래된 영상·사진을
검증 후 폰 밖으로 옮기고, 앱스 화면을 카테고리 폴더로 정리합니다. 순수 Python이며
폰에 따로 설치할 앱은 없습니다(한글 입력에만 ADBKeyboard 선택 사용).

## 기능

| 모듈 | 하는 일 | 안전장치 |
|---|---|---|
| `aapap.ui` | 화면 읽기(`dump`/`show`), `tap_text`, `wait_text`, 스와이프, 한글 입력, 스크린샷 | 전체 일치 정규식, 부분 일치 오탭 방지 |
| `aapap.apps` | 기준일 이후 안 쓴 앱 목록(용량 포함), 목록대로 삭제 | 기본은 미리보기, 삭제 후 목록 다시 확인 |
| `aapap.media` | 폴더를 외장 디스크로 백업, 크기 검증된 파일만 폰에서 삭제 | 기본 미리보기, 이어하기, 파일별 기록 |
| `aapap.folders` | JSON 계획대로 앱스 폴더 생성·채우기(삼성 One UI) | 체크 검증, 끝나고 폴더 다시 읽기 |

## 빠른 시작

```bash
# USB 또는 Wi-Fi/Tailscale(먼저 무선 디버깅 켜기)
adb connect 100.x.y.z:5555
export ADB_SERIAL=100.x.y.z:5555
python test_aapap.py                      # 폰 없이 자체 점검
python -c "from aapap.ui import show; show()"
python -m aapap.apps report --since 2026-06-01
python -m aapap.media DCIM/Old --dest /Volumes/Backup/phone          # 미리보기
python -m aapap.folders examples/plan.json
```

## 에이전트 원칙

- **비밀번호·PIN·인증번호·카드번호는 입력하지 않습니다.** 받는 사람·금액 같은 칸만 채우고
  최종 확인 화면에서 멈춘 뒤 사람이 인증합니다. env 파일에 저장하지도 않습니다.
- 삭제는 백업 검증 뒤에만, 앱 삭제는 명시한 목록만 합니다.
- 일부 은행·보안 앱은 개발자 옵션이나 무선 디버깅이 켜져 있으면 실행되지 않습니다.
  의도된 보안이므로 우회하지 않습니다.
- 게임처럼 화면을 직접 그리는 앱은 글자가 안 읽힙니다. 스크린샷·이미지 매칭을 쓰고,
  게임 약관을 지키세요(매크로는 계정 정지 사유가 될 수 있습니다).

## 한계

- 네트워크 너머로 화면 읽기+누르기 한 번에 0.5~1초 → 양식·일상 작업용, 실시간 게임은 불가.
- `aapap.folders`는 한국어 One UI에서 검증했습니다. `LABELS`의 영어 값은 미검증입니다.
- 사용 기록(`dumpsys usagestats`)은 최근 몇 달만 남습니다. "안 씀"은 그 기간 안의 기준입니다.

## 라이선스

소스 공개(오픈소스 아님). 깃허브 포크는 허용, 외부 복제·재게시·AI 학습 수집·재구현
(클린룸 포함)은 금지입니다. [LICENSE](LICENSE), [NOTICE](NOTICE) 참고.

© 2026 kims6305-bjk
