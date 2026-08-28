# 🤹 Content Creator Skills

<div align="center">

**Agent skills that turn raw footage into finished, ready-to-post content — for any AI coding agent that supports skills.**

[![CI](https://github.com/abbylester1/video-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/abbylester1/video-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Stars](https://img.shields.io/github/stars/abbylester1/video-skills?style=social)](https://github.com/abbylester1/video-skills/stargazers)

</div>

A collection of [Agent Skills](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) for content creators who use AI coding agents (Claude Code, Codex CLI, Cursor, Gemini CLI, OpenClaw) to speed up their content pipeline.

**Originally created by [Nidhi Singh](https://github.com/nidhi-singh02)**, enhanced and maintained here with additional tooling, tests, and CI.

---

## 📦 Skills

| Skill | What it does | Status |
|-------|-------------|--------|
| **[shorts-from-takes](skills/shorts-from-takes/)** | Combine raw clips into a finished vertical Short (1080×1920): trimmed, ordered, fit to vertical, with captions, title card, audio normalization, and platform-tuned posting metadata for YouTube/Instagram/X/TikTok. | ✅ Stable |
| **[video-to-articles](skills/video-to-articles/)** | Convert a recorded video into ready-to-post articles for X, Medium, and LinkedIn — in your voice, with a paste-ready HTML twin, cover image, and mechanical verification. | ✅ Stable |

---

## 🚀 Quickstart

```bash
npx skills@latest add abbylester1/video-skills
```

Then pick which skills you want and which agents to install them on.

Once installed, just ask your agent naturally:

> *"Cut a Short from these clips"* → triggers **shorts-from-takes**

> *"Turn this video into a Medium article"* → triggers **video-to-articles**

---

## 📋 Skill Comparison

| Feature | shorts-from-takes | video-to-articles |
|---------|------------------|-------------------|
| Input | Raw video clips (.mp4, .mov) | Video file or transcript |
| Output | Rendered 1080×1920 Short + metadata | Markdown article + HTML twin + cover |
| Platforms | YouTube Shorts, Instagram Reels, X, TikTok | X Articles, Medium, LinkedIn |
| Voice | Hormozi-style (default) | Your own voice profile |
| Requires | ffmpeg, Python 3, pillow | Python 3, Playwright MCP (optional) |
| Tests | ✅ 54 unit tests | ✅ 151 unit tests |
| CI | ✅ GitHub Actions | ✅ GitHub Actions |

---

## 🧪 Running Tests

Each skill has its own test suite. From the repo root:

```bash
# shorts-from-takes tests
cd skills/shorts-from-takes/scripts
pip install -r ../requirements.txt pytest
python -m pytest test_build.py -v

# video-to-articles tests
cd skills/video-to-articles/scripts
python -m pytest test_verify_article.py -v
```

---

## 📁 Repo Structure

```
.
├── .github/workflows/ci.yml     # GitHub Actions CI
├── skills/
│   ├── shorts-from-takes/       # Vertical Short renderer
│   │   ├── SKILL.md             # Agent skill definition
│   │   ├── README.md            # User-facing docs
│   │   ├── scripts/
│   │   │   ├── build.py         # Render engine
│   │   │   ├── test_build.py    # 54 tests
│   │   │   └── spec.example.json
│   │   ├── references/          # Reference docs
│   │   └── assets/              # Bundled fonts
│   └── video-to-articles/       # Video → article converter
│       ├── SKILL.md             # Agent skill definition
│       ├── README.md            # User-facing docs
│       ├── scripts/
│       │   ├── verify_article.py # 377-line verifier
│       │   ├── test_verify_article.py  # 151 tests
│       │   └── ...              # Cover helpers
│       ├── references/          # Platform-specific guides
│       ├── assets/              # Cover templates, fonts
│       └── evals/               # Eval fixtures
├── LICENSE
├── CONTRIBUTING.md
└── README.md
```

---

## ✨ Enhancements Over Original

This fork adds the following improvements to the original skills:

- **✅ Spec validator** — `--validate-spec` mode catches spec.json errors before 10-minute renders fail
- **✅ Prerequisite checks** — friendly error messages for missing ffmpeg/ffprobe/pillow
- **✅ Progress output** — live `[3/7]` status during renders so you know what's happening
- **✅ Unit tests** — 205 total tests across both skills
- **✅ CI pipeline** — GitHub Actions runs tests on every push and PR
- **✅ Better error messages** — no more cryptic tracebacks for missing tools
- **✅ Professional documentation** — README, CONTRIBUTING, and updated skill docs

---

## 📄 License

MIT License — see [LICENSE](LICENSE). Original skills by [Nidhi Singh](https://github.com/nidhi-singh02). Bundled fonts retain their own licenses — see [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

---

<div align="center">
Built for content creators, by content creators.
</div>