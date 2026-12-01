# Antigravity CLI 상태줄 커스터마이징 가이드

이 문서는 `statusline.py`의 환경변수 옵션과 `stdin` JSON payload 구조를 설명합니다.

## 1. 환경변수 옵션

| 환경변수 | 기본값 | 허용값 | 설명 |
|---|---|---|---|
| `AGY_STATUSLINE_QUOTA_MODE` | `used` | `used`, `remaining` | `used`는 사용률(`1 - remaining_fraction`)을 표시합니다. `remaining`은 잔여율(`remaining_fraction`)을 표시합니다. |
| `AGY_STATUSLINE_POOLS` | `gemini,3p` | `gemini,3p`, `gemini`, `3p`, `auto` | 표시할 쿼터 풀을 지정합니다. `auto`는 모델 이름에 `gemini`가 있으면 `gemini`만, 없으면 `3p`만 표시합니다. |
| `AGY_STATUSLINE_HIDE_RESET_AT_ZERO` | `1` | `1`, `0` | `1`이고 `used` 모드이며 사용률이 `0%`이면 리셋 시간을 생략합니다. |
| `AGY_STATUSLINE_SHORT_MODEL` | `0` | `1`, `0` | `1`이면 ` (Medium)`, ` (High)`, ` (Low)`를 `(M)`, `(H)`, `(L)`로 축약합니다. |
| `AGY_STATUSLINE_SEP` | `  │  ` | 임의 문자열 | 각 상태 항목 사이의 구분자입니다. |
| `AGY_STATUSLINE_DEBUG_PAYLOAD` | 빈 문자열 | 파일 경로 | 경로가 지정되면 수신한 JSON payload를 해당 파일에 기록합니다. |

## 2. `settings.json` 적용 예시

`~/.gemini/antigravity-cli/settings.json`의 `statusLine.command` 앞에 `env`를 붙이면 옵션을 바로 적용할 수 있습니다.

### 잔여율 모드로 변경

```json
{
  "statusLine": {
    "type": "command",
    "command": "env AGY_STATUSLINE_QUOTA_MODE=remaining python3 ~/.gemini/antigravity-cli/statusline.py",
    "enabled": true,
    "stack_with_default": false
  }
}
```

### 활성 모델 풀만 표시하고 모델명 축약

```json
{
  "statusLine": {
    "type": "command",
    "command": "env AGY_STATUSLINE_POOLS=auto AGY_STATUSLINE_SHORT_MODEL=1 python3 ~/.gemini/antigravity-cli/statusline.py",
    "enabled": true,
    "stack_with_default": false
  }
}
```

참고로 `settings.json`의 `command`에서 `~`가 셸에 따라 확장되지 않을 수 있습니다. 직접 편집할 때는 `/Users/<사용자명>/.gemini/antigravity-cli/statusline.py`처럼 절대 경로를 사용하십시오.

## 3. 옵션별 출력 비교

동일한 입력(`Orchestrator (Neon)`, `gemini-5h` 잔여 `0.99`, `3p-5h` 잔여 `1.0`)을 넣었을 때의 출력 차이입니다.

- 기본 설정(`used`, `gemini,3p`):
  `🤖 Orchestrator (Neon)  │  🧠 ctx 0% (0/1M)  │  ⏱ 5h Gemini 1% (4h56m)  │  ⏱ 5h 3p 0%  │  📅 7d Gemini 21% (3d0h)  │  📅 7d 3p 0%`
- 잔여율 모드(`AGY_STATUSLINE_QUOTA_MODE=remaining`):
  `🤖 Orchestrator (Neon)  │  🧠 ctx 0% (0/1M)  │  ⏱ 5h Gemini 99% (4h56m)  │  ⏱ 5h 3p 100% (5h0m)  │  📅 7d Gemini 79% (3d0h)  │  📅 7d 3p 100% (7d0h)`
- 자동 풀 선택(`AGY_STATUSLINE_POOLS=auto`, 모델이 `Orchestrator (Neon)`인 경우 `3p`만 표시):
  `🤖 Orchestrator (Neon)  │  🧠 ctx 0% (0/1M)  │  ⏱ 5h 3p 0%  │  📅 7d 3p 0%`

## 4. `stdin` JSON payload 스키마

Antigravity CLI는 상태줄 명령의 `stdin`으로 아래 필드를 포함한 JSON 객체를 전달합니다.

- `model`: `display_name`(표시 이름), `id`(모델 식별자)
- `context_window`:
  - `used_percentage`: 컨텍스트 사용 비율(0~100)
  - `total_input_tokens`: 누적 입력 토큰 수
  - `context_window_size`: 전체 컨텍스트 크기(예: `1048576`)
- `quota`:
  - `gemini-5h`, `gemini-weekly`, `3p-5h`, `3p-weekly` 키를 가집니다.
  - 각 항목에는 `remaining_fraction`(0.0~1.0), `reset_in_seconds`(정수 초), `reset_time`(ISO-8601 UTC 문자열)이 포함됩니다.
- `rate_limits` (`quota`가 없을 때의 대체 필드):
  - `five_hour`, `seven_day` 키를 가집니다.
  - 각 항목에는 `used_percentage`, `resets_at`(Unix 타임스탬프)가 포함됩니다.
