# Contributing

Thanks for your interest in improving these skills! Here's how to get started.

## Development Setup

### Prerequisites

- **Python 3.10+** — the scripts target Python 3.10+
- **ffmpeg + ffprobe** — required for shorts-from-takes rendering
  ```bash
  # macOS
  brew install ffmpeg

  # Ubuntu/Debian
  sudo apt-get install ffmpeg

  # Windows (WSL recommended)
  sudo apt-get install ffmpeg
  ```
- **Node.js 18+** — only if you're testing the `skills@latest` installer flow

### Clone & Install

```bash
git clone https://github.com/abbylester1/video-skills.git
cd video-skills

# shorts-from-takes
cd skills/shorts-from-takes/scripts
pip install -r ../requirements.txt
pip install pytest  # for running tests

# video-to-articles
cd skills/video-to-articles/scripts
pip install pytest  # for running tests
```

## Making Changes

### Code Style

- **Python**: We use [ruff](https://docs.astral.sh/ruff/) for linting and formatting. Run before committing:
  ```bash
  pip install ruff
  ruff check skills/ --ignore=E501,E731
  ruff format skills/
  ```
- Keep line length reasonable (~100 chars max for prose, no hard limit for code)
- One paragraph = one line in markdown files (same convention as the article verifier enforces)

### Modifying a Skill

Each skill is self-contained in `skills/<name>/`. The key files are:

| File | Purpose |
|------|---------|
| `SKILL.md` | Agent skill definition — edit this to change what the agent does |
| `README.md` | User-facing documentation — keep in sync with the skill |
| `scripts/` | Supporting scripts (render engine, verifier, helpers) |
| `references/` | Platform-specific guides and reference docs |
| `assets/` | Templates, fonts, and design assets |

### Testing

```bash
# shorts-from-takes
cd skills/shorts-from-takes/scripts
python -m pytest test_build.py -v

# video-to-articles
cd skills/video-to-articles/scripts
python -m pytest test_verify_article.py -v
```

All tests must pass before submitting a PR. We also run CI on every push — see `.github/workflows/ci.yml`.

### Adding a New Skill

1. Create `skills/<your-skill>/SKILL.md` following the existing format
2. Add `skills/<your-skill>/README.md` with user-facing docs
3. Add your scripts in `skills/<your-skill>/scripts/`
4. Add tests in `skills/<your-skill>/scripts/test_*.py`
5. Update the top-level `README.md` to list your skill
6. Update `.github/workflows/ci.yml` to run your tests in CI

## Pull Request Process

1. Fork the repo and create a feature branch
2. Make your changes (include tests!)
3. Run the test suites — all must pass
4. Run `ruff check skills/` — no new warnings
5. Submit a PR with a clear description of what changed and why

## Reporting Issues

Open an issue with:
- Which skill you're using
- What you expected to happen
- What actually happened (include error output)
- Your environment (OS, Python version, ffmpeg version)

## License

By contributing, you agree that your contributions will be licensed under the MIT License (see [LICENSE](LICENSE)).