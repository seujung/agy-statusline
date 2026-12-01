#!/usr/bin/env python3
"""Antigravity CLI(agy) 커스텀 상태줄 포맷터."""

from datetime import datetime
import json
import os
import sys
import time


POOL_LABELS = {
    "gemini": ("5h Gemini", "7d Gemini"),
    "3p": ("5h 3p", "7d 3p"),
}


def fmt_duration(seconds):
    """초 단위 시간을 d/h/m 형식으로 변환한다."""
    if seconds is None:
        return ""
    rem = max(0, int(seconds))
    d, rem = divmod(rem, 86400)
    h, rem = divmod(rem, 3600)
    m = rem // 60
    if d > 0:
        return f"{d}d{h}h"
    if h > 0:
        return f"{h}h{m}m"
    return f"{m}m"


def fmt_reset(ts):
    """Unix 타임스탬프 기준 남은 리셋 시간을 반환한다."""
    if not ts:
        return ""
    return fmt_duration(ts - time.time())


def fmt_quota_reset(entry):
    """quota 항목의 reset_in_seconds 또는 reset_time을 남은 시간으로 변환한다."""
    sec = entry.get("reset_in_seconds")
    if sec is not None:
        return fmt_duration(sec)
    rt = entry.get("reset_time")
    if isinstance(rt, str) and rt:
        try:
            dt = datetime.fromisoformat(rt.replace("Z", "+00:00"))
            return fmt_duration(dt.timestamp() - time.time())
        except Exception:
            pass
    return ""


def fmt_tokens(n):
    """토큰 수를 읽기 쉬운 K/M 단위로 축약한다."""
    if n is None:
        return "0"
    if n >= 1_000_000:
        if n % 1_048_576 == 0:
            return f"{n // 1_048_576}M"
        v = f"{n / 1_000_000:.1f}".rstrip("0").rstrip(".")
        return f"{v}M"
    if n >= 100_000:
        return f"{n / 1_000:.0f}k"
    if n >= 1_000:
        v = f"{n / 1_000:.1f}".rstrip("0").rstrip(".")
        return f"{v}k"
    return str(int(n))


def resolve_pools(pools_env, model_key):
    """표시할 쿼터 풀 목록을 결정한다."""
    raw = (pools_env or "gemini,3p").strip().lower()
    if raw == "auto":
        return ["gemini"] if "gemini" in model_key else ["3p"]
    pools = []
    for item in raw.split(","):
        name = item.strip()
        if name in POOL_LABELS and name not in pools:
            pools.append(name)
    return pools or ["gemini", "3p"]


def fmt_quota_part(icon, label, entry, quota_mode, hide_reset_at_zero):
    """단일 quota 항목을 상태줄 문자열로 포맷한다."""
    rem = entry.get("remaining_fraction")
    if rem is None:
        return None
    rem_val = float(rem)
    if quota_mode == "remaining":
        pct = max(0.0, min(100.0, rem_val * 100.0))
    else:
        pct = max(0.0, min(100.0, (1.0 - rem_val) * 100.0))

    pct_int = round(pct)
    if hide_reset_at_zero and quota_mode == "used" and pct_int == 0:
        return f"{icon} {label} {pct_int}%"

    reset_str = fmt_quota_reset(entry)
    if reset_str:
        return f"{icon} {label} {pct_int}% ({reset_str})"
    return f"{icon} {label} {pct_int}%"


def fmt_rate_limit_part(icon, label, entry, quota_mode, hide_reset_at_zero):
    """rate_limits fallback 항목을 상태줄 문자열로 포맷한다."""
    used = float(entry.get("used_percentage") or 0)
    pct = max(0.0, min(100.0, 100.0 - used if quota_mode == "remaining" else used))
    pct_int = round(pct)
    if hide_reset_at_zero and quota_mode == "used" and pct_int == 0:
        return f"{icon} {label} {pct_int}%"

    reset_str = fmt_reset(entry.get("resets_at"))
    if reset_str:
        return f"{icon} {label} {pct_int}% ({reset_str})"
    return f"{icon} {label} {pct_int}%"


def format_statusline(data, env=None):
    """payload dict를 한 줄의 상태줄 문자열로 변환한다."""
    env = env if env is not None else os.environ
    sep = env.get("AGY_STATUSLINE_SEP", "  │  ")
    short_model = env.get("AGY_STATUSLINE_SHORT_MODEL", "0") == "1"
    quota_mode = env.get("AGY_STATUSLINE_QUOTA_MODE", "used").strip().lower()
    if quota_mode not in ("used", "remaining"):
        quota_mode = "used"
    hide_reset_at_zero = env.get("AGY_STATUSLINE_HIDE_RESET_AT_ZERO", "1") == "1"

    model_info = data.get("model") or {}
    model = model_info.get("display_name") or model_info.get("id") or "Unknown"
    if short_model:
        for full, short in [(" (Medium)", "(M)"), (" (High)", "(H)"), (" (Low)", "(L)")]:
            model = model.replace(full, short)

    cw = data.get("context_window") or {}
    ctx_pct = cw.get("used_percentage") or 0
    ctx_size = cw.get("context_window_size") or 0
    ctx_used = cw.get("total_input_tokens")
    if ctx_used is None and ctx_size > 0:
        ctx_used = round(ctx_pct / 100 * ctx_size)
    if ctx_used is None:
        ctx_used = 0

    if ctx_size > 0:
        ctx_part = f"🧠 ctx {round(ctx_pct)}% ({fmt_tokens(ctx_used)}/{fmt_tokens(ctx_size)})"
    else:
        ctx_part = f"🧠 ctx {round(ctx_pct)}%"

    parts = [f"🤖 {model}", ctx_part]

    quota = data.get("quota") or {}
    if quota:
        model_key = f"{model_info.get('id', '')} {model_info.get('display_name', '')}".lower()
        pools = resolve_pools(env.get("AGY_STATUSLINE_POOLS"), model_key)

        for pool in pools:
            entry = quota.get(f"{pool}-5h")
            if entry:
                part = fmt_quota_part(
                    "⏱", POOL_LABELS[pool][0], entry, quota_mode, hide_reset_at_zero
                )
                if part:
                    parts.append(part)

        for pool in pools:
            entry = quota.get(f"{pool}-weekly")
            if entry:
                part = fmt_quota_part(
                    "📅", POOL_LABELS[pool][1], entry, quota_mode, hide_reset_at_zero
                )
                if part:
                    parts.append(part)
    else:
        rl = data.get("rate_limits") or {}
        if "five_hour" in rl:
            parts.append(
                fmt_rate_limit_part("⏱", "5h", rl["five_hour"], quota_mode, hide_reset_at_zero)
            )
        if "seven_day" in rl:
            parts.append(
                fmt_rate_limit_part("📅", "7d", rl["seven_day"], quota_mode, hide_reset_at_zero)
            )

    return sep.join(parts)


def main():
    raw = sys.stdin.read()
    if not raw or not raw.strip():
        return
    try:
        data = json.loads(raw)
    except Exception:
        return
    if not isinstance(data, dict):
        return

    debug_path = os.environ.get("AGY_STATUSLINE_DEBUG_PAYLOAD", "").strip()
    if debug_path:
        try:
            parent = os.path.dirname(os.path.abspath(debug_path))
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(debug_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    print(format_statusline(data))


if __name__ == "__main__":
    main()
