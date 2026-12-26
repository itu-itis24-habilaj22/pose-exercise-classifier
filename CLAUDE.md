# Pose-Based Exercise Classifier and Rep Counter

Graduation project ("Personal Trainer AI"). The user is learning as they go: explain one step at
a time, wait for them to confirm before moving on, and let them run git commands themselves.
Advisor: Prof. Dr. Mehmet Keskinöz.

## Environment
- Windows, PowerShell, VS Code.
- Python 3.12 virtual environment in `.venv` (system default is 3.14, which MediaPipe may not
  support). Activate with `.venv\Scripts\activate`.
- GitHub: https://github.com/itu-itis24-habilaj22/pose-exercise-classifier (public, branch `main`,
  protected: PR + squash only, required checks lint/test/dependency-scan).
- MediaPipe 1.5: the legacy `mp.solutions` API is gone. Use the Tasks API
  (`mediapipe.tasks.python.vision.PoseLandmarker`) with `models/pose_landmarker_full.task`.
- Models are not in git: CI downloads them from the `v0.2.0-baseline` GitHub Release.
- PostgreSQL 18 locally (port 5432, user postgres); password only in the user's `.env`.

## Workflow (Roadmap_v2, Phase R)
- Branch `<type>/wbs-<id>-<name>`, commits and PR title "WBS-<id>: ...", PR template, 3 checks
  green, Squash and merge. Set the PR title (it defaults to the first commit message).
- Bugs: `fix/` branch; push the failing test first (red CI), then the fix.
- PR descriptions and release notes: plain first-person prose, like a human wrote them.
- Status of each WBS task: `docs/WBS.md`. Requirements: `docs/REQUIREMENTS.md`. Changes:
  `CHANGELOG.md`. How to work: `CONTRIBUTING.md`.
- Only do the current phase; don't build ahead.

## Code
- `src/`: ML pipeline and product scripts (features, rep_counter, extract_poses, check_quality,
  make_sequences, train_classifier, train_lstm, predict, benchmark_speed, pose_demo,
  counter_demo, copy_dataset).
- `scripts/exploration/`: Phase 1 learning scripts (OpenCV basics, explore_videos, plot_poses).
- `backend/`: Flask app (`python -m backend.app`; `flask --app backend.app init-db`).
- Tests: `python -m pytest` (tests/conftest.py adds `src/` to the path). ML tests use the
  user's own clips in `tests/fixtures/videos/` (Kaggle videos must not be published).

## Decisions and lessons
- Exercises: squat, pushup, curl (not burpees). 26 squat videos is enough. PyTorch `.pt`, not
  Keras. "Mobile inference" = fast server-side inference (~36 ms/frame).
- Rep thresholds: squat knee 120/140, pushup elbow 110/140, curl uses 2D `wrist_height`
  0.3/0.6 with auto_start (front-view 3D elbow angle never gets small enough).
  `MIN_DOWN_FRAMES = 2` ignores one-frame dips (3 breaks dataset push-up_25).
- Excluded videos: push-up_52 (two people), squat_4 (view blocked). Single-person app.
- Split train/test BY VIDEO (30-frame windows overlap). One torso scale per video (90th pct).
- The API votes over the whole session (standing still must not flip the exercise).
- Never rely on GC to close MediaPipe landmarkers (deadlocks pytest): close sessions explicitly
  (`SessionStore.close_all()`).
- Known issue WBS-R.5.4 (GitHub issue #10): with MediaPipe 1.5, `pushup_1_full` counts 6 (elbow misread while
  getting up); test is a strict xfail. Needs a posture check.
- pip-audit ignores Pillow CVE-2026-137940 (no fix, unused); remove when Pillow is fixed.
- Before deploy (Phase 4E): own SECRET_KEY, Flask-Migrate, gunicorn 1 process + threads.
- Deferred by roadmap: free-tier limits + Stripe (4D), demo videos and form score (4A).

## Progress
- Phases 1 and 2 (2A ML, 2B Flask backend) complete. Phase R complete (2026-12-26): R.0–R.7
  released as `v0.2.1`; R.8 coverage 86%, CI gate 80% (NFR-07 met); R.9 released as `v0.2.2`.
  R.5.4 deferred (issue #10). Phase 3 (React frontend) starts 2027-01-04. Status of every task: `docs/WBS.md`.
