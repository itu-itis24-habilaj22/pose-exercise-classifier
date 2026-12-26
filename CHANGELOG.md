# Changelog

The notable changes to this project, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Each release matches a git tag and
a GitHub Release, and the WBS IDs point to [docs/WBS.md](docs/WBS.md).

## [Unreleased]

## [0.2.2] - 2026-12-26

The end of Phase R: every requirement of the phase is met, including 80% test coverage.

### Added
- Tests for the parts of the ML pipeline that only ever ran by hand: pose extraction, the
  video quality check, building the training sequences, the split by video, and both
  training scripts. They use a short piece of my own clip or small made-up data, so they need
  no dataset and run in seconds. Coverage went from 67% to 86%. (WBS-R.8)
- Issue #10 for the push-up bug that is left for later (WBS-R.5.4).
- The pull request template asks what an AI assistant did and what I did myself.

### Changed
- The coverage minimum in CI went from 67% to 80%, so NFR-07 is met. (WBS-R.8)

### Known issues
- The extra push-up when getting up is still open, now as issue #10 (WBS-R.5.4).

## [0.2.1] - 2026-12-26

Phase R: bringing the work of Phases 1 and 2 into a branch and pull request workflow.

### Known issues
- On my own push-up clip with the getting-up part left in, MediaPipe 1.5 misreads the elbow as
  bent for 4 frames and a 6th push-up is counted. The test for it is marked as an expected
  failure. The fix is a posture check (body roughly horizontal) and is planned as WBS-R.5.4.

### Added
- CI now has three separate checks: `lint` (ruff), `test` (pytest with a 54% coverage
  minimum) and `dependency-scan` (pip-audit). (WBS-R.1, #1)
- `requirements-dev.txt` for development tools, and `pyproject.toml` with the ruff, pytest
  and coverage settings. (WBS-R.1, #1)
- `main` is protected by a ruleset: changes only through pull requests, all three checks must
  pass, no force pushes or deletion. (WBS-R.2)
- Requirement IDs in `docs/REQUIREMENTS.md`, the work breakdown in `docs/WBS.md`, a pull
  request template, `CONTRIBUTING.md` and this changelog. (WBS-R.3, #2)
- Three short clips I recorded myself (curl, push-up, squat) in `tests/fixtures/videos/`,
  and a classifier test for FR-04. (WBS-R.5)
- The model files are attached to the `v0.2.0-baseline` release, and CI downloads them, so
  the end-to-end tests run on GitHub instead of being skipped. (WBS-R.5)

### Changed
- `requirements.txt` only lists what the app needs to run. pytest, Jupyter, matplotlib and
  seaborn moved to `requirements-dev.txt`. (WBS-R.1, #1)
- The CI workflow file was renamed from `tests.yml` to `ci.yml`. (WBS-R.1, #1)
- The repository is now public. (WBS-R.2)
- Test files are named by requirement ID, for example `test_auth.py` is now
  `test_fr06_auth.py`. The tests themselves did not change. (WBS-R.4, #3)
- The detection test uses my own clips instead of Kaggle videos, and the coverage minimum
  went from 54% to 67%. (WBS-R.5)
- The four Phase 1 learning scripts (OpenCV image and video basics, `explore_videos.py`,
  `plot_poses.py`) moved from `src/` to `scripts/exploration/`, so `src/` only has the code
  the product uses. `find_videos` moved into `extract_poses.py`, which needs it. (WBS-R.6)
- Every package in `requirements.txt` and `requirements-dev.txt` is pinned with `~=` to the
  version CI tests, and CI installs ruff, torch and pip-audit with the same pins. (WBS-R.6)
- The push-up test that counts 6 is now a known failure everywhere, not only on Linux. After
  pinning I upgraded my own setup and got the same 6, so the difference was MediaPipe 1.0.1
  against 1.5, not the operating system. (WBS-R.6)
- The README's project structure matches the folders as they are now. (WBS-R.6)

### Security
- The dependency scan ignores CVE-2026-137940, a crash in Pillow's ImageMath with no fixed
  version yet. Pillow is only installed because of matplotlib (via mediapipe), and this
  project never uses it. The ignore comes out when Pillow releases a fix. (WBS-R.5)

### Fixed
- The live detection API decides the exercise from all votes of the session instead of the
  last 5. Before, standing still for a few seconds after squats switched it to curl, and the
  set would have been saved as curls. (WBS-R.5.3)
- A single misread frame no longer counts as a rep: the value has to stay below the "down"
  threshold for 2 frames in a row. A glitch when I got up after my push-ups had counted a
  6th one. Checked on all evaluation videos (50 push-ups, 23 curls, 22 squats, all right).
  With MediaPipe 1.5 (which CI used already) the same moment is misread for 4 frames and
  still counts a 6th push-up; that test case is marked as a known failure until a posture check
  is added
  (WBS-R.5.4). A wrong rep count in the tests now explains itself (when each rep was counted
  and every dip below the threshold). (WBS-R.5.2)
- Shallow squats are counted: the squat threshold went from 100/140 to 120/140 after my own
  recording showed squats down to only 102–116° being missed (2 of 5). A second squat clip
  and a unit test with those angles cover it. (WBS-R.5.1)
- Five issues reported by ruff: import order, an unused import in the training notebook and
  two lines over 100 characters. (WBS-R.1, #1)

## [0.2.0-baseline] - 2026-11-24

The state of the project at the end of Phase 2 (work done from Oct 6 to Oct 15, 2026),
before the workflow rework. Everything up to here was committed straight to `main`.

### Added
- Pose detection on webcam and video with MediaPipe, keypoint extraction and normalization.
  (WBS-1.1 to 1.5)
- Dataset preparation from the Kaggle "Workout/Exercises Video" set: squats, push-ups and
  bicep curls, filtered by pose quality, cut into 30-frame sequences. (WBS-2.2, 2.3)
- Exercise classifier: Random Forest baseline and an LSTM in PyTorch, 96.6% accuracy on
  unseen videos. (WBS-2.4)
- Rep counter for all three exercises, 71 of 71 reps on the test videos. (WBS-2.1)
- Prediction script, speed benchmark (36 ms per frame), ML documentation and training
  notebook. (WBS-2.5, 2.6)
- Flask backend with PostgreSQL: health check, signup and login with JWT, workouts, history,
  stats, premium progress and the live detection API. (WBS-2.7 to 2.12)
- API documentation, Postman collection, and tests on GitHub Actions. (WBS-2.13, 2.14)

[Unreleased]: https://github.com/itu-itis24-habilaj22/pose-exercise-classifier/compare/v0.2.2...HEAD
[0.2.2]: https://github.com/itu-itis24-habilaj22/pose-exercise-classifier/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/itu-itis24-habilaj22/pose-exercise-classifier/compare/v0.2.0-baseline...v0.2.1
[0.2.0-baseline]: https://github.com/itu-itis24-habilaj22/pose-exercise-classifier/releases/tag/v0.2.0-baseline
