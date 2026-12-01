---
name: agy-statusline
description: Use when installing, configuring, or customizing a custom Antigravity CLI (agy) statusLine that displays model name, context window usage, and 5h/7d Gemini and 3p quota usage. Antigravity CLI 상태줄(statusLine) 설치·설정·커스터마이징 요청에 사용합니다.
---

# Antigravity CLI 상태줄 (`agy-statusline`)

Antigravity CLI(`agy`) 하단 상태줄에 모델 이름, 컨텍스트 사용량, 5시간 및 7일 쿼터 사용률을 한 줄로 표시하는 스킬입니다.

기본 출력 형식은 아래와 같습니다.

```text
🤖 Orchestrator (Neon)  │  🧠 ctx 0% (0/1M)  │  ⏱ 5h Gemini 1% (4h56m)  │  ⏱ 5h 3p 0%  │  📅 7d Gemini 21% (3d0h)  │  📅 7d 3p 0%
```

## 빠른 설치

1. 먼저 `--dry-run`으로 변경 예정 내용을 확인하십시오.

```bash
python3 scripts/install.py --dry-run
```

2. 문제가 없으면 설치를 실행하십시오. 설치 스크립트는 기존 `~/.gemini/antigravity-cli/settings.json`을 타임스탬프 백업 파일로 복사한 뒤 `statusLine` 항목을 갱신합니다.

```bash
python3 scripts/install.py
```

- 스크립트를 복사하지 마십시오. 현재 경로를 그대로 등록하려면 `--in-place` 옵션을 추가하십시오.
- 기본 상태줄 아래에 함께 쌓으려면 `--stack` 옵션을 추가하십시오.

## 동작 확인

설치 전후에 아래 명령으로 샘플 JSON 입력이 예상대로 출력되는지 확인하십시오.

```bash
printf '%s\n' '{"model":{"display_name":"Orchestrator (Neon)"},"context_window":{"used_percentage":0,"total_input_tokens":0,"context_window_size":1048576},"quota":{"gemini-5h":{"remaining_fraction":0.99,"reset_in_seconds":17760},"3p-5h":{"remaining_fraction":1.0,"reset_in_seconds":18000},"gemini-weekly":{"remaining_fraction":0.79,"reset_in_seconds":259200},"3p-weekly":{"remaining_fraction":1.0,"reset_in_seconds":604800}}}' | python3 scripts/statusline.py
```

## 커스터마이징 요약

환경변수로 표시 방식을 바꿀 수 있습니다.

| 환경변수 | 기본값 | 용도 |
|---|---|---|
| `AGY_STATUSLINE_QUOTA_MODE` | `used` | `used`(사용률) 또는 `remaining`(잔여율) 선택 |
| `AGY_STATUSLINE_POOLS` | `gemini,3p` | 표시할 풀 선택 (`gemini,3p`, `gemini`, `3p`, `auto`) |
| `AGY_STATUSLINE_HIDE_RESET_AT_ZERO` | `1` | `used` 모드에서 `0%`일 때 리셋 시간 생략 |
| `AGY_STATUSLINE_SHORT_MODEL` | `0` | `1`이면 모델의 `(Medium)`, `(High)`, `(Low)` 축약 |
| `AGY_STATUSLINE_SEP` | `  │  ` | 항목 구분자 변경 |
| `AGY_STATUSLINE_DEBUG_PAYLOAD` | 빈 문자열 | 지정 경로에 수신 JSON payload 저장 |

자세한 설정 예시와 `stdin` JSON 스키마는 [references/customization.md](./references/customization.md)를 확인하십시오.

## 설정 제거

등록한 `statusLine` 설정을 되돌리려면 아래 명령을 실행하십시오. 기존 `settings.json` 백업을 만든 뒤 `statusLine` 키만 제거합니다.

```bash
python3 scripts/install.py --uninstall
```

## 주의사항

- `scripts/statusline.py`와 `scripts/install.py`는 반드시 `python3 scripts/...` 형태로 실행하십시오.
- 설치 스크립트는 `settings.json`을 수정하기 전에 `.bak.YYYYMMDD-HHMMSS` 백업을 항상 생성합니다.
