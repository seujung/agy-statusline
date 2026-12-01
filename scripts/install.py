#!/usr/bin/env python3
"""Antigravity CLI(agy) settings.json에 커스텀 statusLine을 설치·제거하는 스크립트."""

import argparse
from datetime import datetime
import json
import os
import shutil
import sys


DEFAULT_SETTINGS_PATH = "~/.gemini/antigravity-cli/settings.json"
DEFAULT_INSTALL_DIR = "~/.gemini/antigravity-cli"


def make_backup_path(settings_path):
    """타임스탬프가 포함된 백업 파일 경로를 생성한다."""
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"{settings_path}.bak.{stamp}"


def load_settings(settings_path):
    """기존 settings.json을 읽는다. 파일이 없으면 빈 dict를 반환한다."""
    if not os.path.exists(settings_path):
        return {}
    with open(settings_path, "r", encoding="utf-8") as f:
        content = f.read().strip()
    if not content:
        return {}
    data = json.loads(content)
    if not isinstance(data, dict):
        raise ValueError(f"settings.json 최상위 타입이 객체가 아닙니다: {type(data).__name__}")
    return data


def save_settings(settings_path, data):
    """settings.json에 JSON을 저장한다."""
    parent = os.path.dirname(os.path.abspath(settings_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(settings_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Antigravity CLI(agy) 커스텀 statusLine 설치 및 제거 도구"
    )
    parser.add_argument(
        "--settings-path",
        default=DEFAULT_SETTINGS_PATH,
        help=f"settings.json 경로 (기본값: {DEFAULT_SETTINGS_PATH})",
    )
    parser.add_argument(
        "--install-dir",
        default=DEFAULT_INSTALL_DIR,
        help=f"statusline.py를 복사할 디렉터리 (기본값: {DEFAULT_INSTALL_DIR})",
    )
    parser.add_argument(
        "--in-place",
        action="store_true",
        help="statusline.py를 복사하지 않고 현재 스크립트 경로를 직접 등록합니다.",
    )
    parser.add_argument(
        "--stack",
        action="store_true",
        help="stack_with_default를 true로 설정합니다.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="파일을 수정하지 않고 예정된 변경 내용만 출력합니다.",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="settings.json에서 statusLine 설정을 제거합니다.",
    )
    return parser.parse_args(argv)


def run_uninstall(settings_path, dry_run):
    if not os.path.exists(settings_path):
        print(f"설정 파일이 없습니다: {settings_path}")
        return 0

    data = load_settings(settings_path)
    if "statusLine" not in data:
        print(f"제거할 statusLine 설정이 없습니다: {settings_path}")
        return 0

    if dry_run:
        print(f"[dry-run] 백업 생성 예정: {make_backup_path(settings_path)}")
        print(f"[dry-run] {settings_path}에서 statusLine 키를 제거합니다.")
        return 0

    backup_path = make_backup_path(settings_path)
    shutil.copy2(settings_path, backup_path)
    del data["statusLine"]
    save_settings(settings_path, data)
    print(f"백업 생성: {backup_path}")
    print(f"statusLine 설정 제거 완료: {settings_path}")
    return 0


def run_install(args, settings_path, install_dir):
    source_script = os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "statusline.py")
    )
    if not os.path.exists(source_script):
        print(f"원본 스크립트를 찾을 수 없습니다: {source_script}", file=sys.stderr)
        return 1

    if args.in_place:
        target_script = source_script
    else:
        target_script = os.path.abspath(os.path.join(install_dir, "statusline.py"))

    data = load_settings(settings_path)
    new_statusline = {
        "type": "command",
        "command": f"python3 {target_script}",
        "enabled": True,
        "stack_with_default": bool(args.stack),
    }

    if args.dry_run:
        if not args.in_place:
            print(f"[dry-run] 스크립트 복사 예정: {source_script} -> {target_script}")
        if os.path.exists(settings_path):
            print(f"[dry-run] 백업 생성 예정: {make_backup_path(settings_path)}")
        print(f"[dry-run] {settings_path}에 적용할 statusLine 설정:")
        print(json.dumps(new_statusline, indent=2, ensure_ascii=False))
        return 0

    if not args.in_place:
        os.makedirs(install_dir, exist_ok=True)
        if os.path.abspath(source_script) != os.path.abspath(target_script):
            shutil.copy2(source_script, target_script)
        os.chmod(target_script, 0o755)
        print(f"스크립트 설치 완료: {target_script}")

    if os.path.exists(settings_path):
        backup_path = make_backup_path(settings_path)
        shutil.copy2(settings_path, backup_path)
        print(f"백업 생성: {backup_path}")

    data["statusLine"] = new_statusline
    save_settings(settings_path, data)
    print(f"settings.json 갱신 완료: {settings_path}")
    return 0


def main(argv=None):
    args = parse_args(argv)
    settings_path = os.path.abspath(os.path.expanduser(args.settings_path))
    install_dir = os.path.abspath(os.path.expanduser(args.install_dir))

    if args.uninstall:
        return run_uninstall(settings_path, args.dry_run)
    return run_install(args, settings_path, install_dir)


if __name__ == "__main__":
    sys.exit(main())
