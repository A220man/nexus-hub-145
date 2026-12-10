# Changelog

## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

# nexus-hub-145 Changelog

## [Unreleased]

### Added
- Voice/TTS infrastructure fix (issue #74): espeak-ng data path handling for phonemizer >= 3.4 compatibility
  - `core/tts/tts.py`: Added `_fix_espeak_data_path()` function that sets `ESPEAK_DATA_PATH` env var to parent of `espeak-ng-data` and nulls `get_data_path(lambda: None)` before kokoro_onnx import
  - `scripts/setup.sh`: Added `deps voice` target with self-check that verifies 140 espeak languages are supported
  - `tools/fetch.sh voice`: Added voice model fetch placeholder

### Changed
- Updated project structure with core/tts, scripts, tools directories
- Updated PLAN.md with phase-based roadmap

## [0.1.0] - 2026-12-10
- Initial project setup
- Voice/TTS infrastructure implementation
