# Changes

## Unreleased

### Added

- A bilingual local editor, a Python entry point and a JSON command-line interface.
- An independent-task planner with explicit completion, time already spent, a reserve and deterministic tie handling. Each deferred task shows its individual time shortfall.
- A synthetic conference-room setup example with a 60-, 90- and 120-minute walkthrough.
- Regression tests for the input boundary, selection algorithm, local server and launcher. A separate exhaustive comparison covers 240 small inputs.
- A Chinese guide, design notes and a reusable issue report.

### Fixed

- Read bounded loopback request bodies before replying to avoid intermittent connection resets on Windows.
