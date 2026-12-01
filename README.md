# agy-statusline

A custom `statusLine` skill for Antigravity CLI (`agy`) that displays the active model name, context window usage, and 5-hour/7-day quota usage in a single line.

## Preview

```text
🤖 Orchestrator (Neon)  │  🧠 ctx 0% (0/1M)  │  ⏱ 5h Gemini 1% (4h56m)  │  ⏱ 5h 3p 0%  │  📅 7d Gemini 21% (3d0h)  │  📅 7d 3p 0%
```

## Requirements

- Python 3.8 or later (standard library only, no external dependencies)
- Antigravity CLI (`agy`)

## Directory Structure

```text
agy-statusline/
├── SKILL.md
├── README.md
├── scripts/
│   ├── statusline.py
│   └── install.py
├── references/
│   └── customization.md
└── tests/
    └── test_statusline.py
```

## Installation

### Option 1: Register as an Antigravity Skill

To register globally, copy or symlink this directory to `~/.gemini/config/skills/agy-statusline`:

```bash
ln -s /path/to/agy-statusline ~/.gemini/config/skills/agy-statusline
```

To use it only in a specific repository, place it under `.agents/skills/agy-statusline` in that repository.

### Option 2: Install the StatusLine Directly

If you want to apply the statusline directly without registering the skill, run:

```bash
python3 scripts/install.py --dry-run
python3 scripts/install.py
```

By default, `install.py` copies `scripts/statusline.py` to `~/.gemini/antigravity-cli/statusline.py` and updates the `statusLine` entry in `~/.gemini/antigravity-cli/settings.json`. If `settings.json` already exists, a timestamped backup is created first.

To remove the `statusLine` configuration, run:

```bash
python3 scripts/install.py --uninstall
```

## Customization

You can configure used vs. remaining percentage display, quota pool selection (`gemini,3p`, `auto`, etc.), model name shortening, and separators via environment variables. See [references/customization.md](./references/customization.md) for all options and `settings.json` examples.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
