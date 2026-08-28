# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.0.0] - 2026-08-28

### Added
- `shorts-from-takes` skill: combine raw clips into a finished vertical Short (1080×1920) — trimmed, ordered, captioned, with title card, audio normalization, and platform-tuned posting metadata. 54 unit tests.
- `video-to-articles` skill: convert a recorded video into ready-to-post articles for X, Medium, and LinkedIn, with a paste-ready HTML twin, cover image, and mechanical verification. 151 unit tests.
- GitHub Actions CI running both skills' test suites plus lint on every push and PR.
- Enhancements over the original skills: spec validator, prerequisite checks, live render progress output, friendlier error messages.

### Fixed
- CI lint job pinned to `ruff==0.16.5` after an unpinned install picked up a newer ruff release that expanded its default rule set and broke the build without any code change.
- License file no longer mixes the bundled-fonts appendix into the MIT text (was preventing GitHub's license detector from recognizing it as MIT) — moved to `THIRD_PARTY_LICENSES.md`.
