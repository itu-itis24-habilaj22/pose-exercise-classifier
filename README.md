# Pose-Based Exercise Classifier and Rep Counter

> Graduation project, Istanbul Technical University. Advisor: Prof. Dr. Mehmet Keskinöz.

The machine-learning core of a **Personal Trainer AI**: from a video of one person
exercising, it recognizes the exercise (**squat, push-up, biceps curl**) and counts the
repetitions. A web app (Flask backend, React frontend) will be built on top of it.

```
video ─► pose detection ─► normalized keypoints ─► LSTM (30-frame sequences) ─► exercise
          (MediaPipe)                                                              │
             └──────────► joint angle / wrist height per frame ─► rep counter ◄────┘ ─► reps
```

## Results

| | Result | Roadmap target |
|---|---|---|
| Exercise classification (LSTM, unseen videos, 3 splits by video) | **96.6%** accuracy | > 80% |
| Rep counting (single person, clear view) | squat 13/13, push-up 40/40, curl 18/18 | > 95% |
| Speed (pose + classification + counting, laptop CPU) | **36 ms per frame** (≈ 28 fps) | < 100 ms |

Details (data, methods, evaluation and limitations): [docs/ML_MODEL_DOCS.md](docs/ML_MODEL_DOCS.md).

## Installation

Developed with **Python 3.12** (MediaPipe may not support newer versions).

```powershell
git clone https://github.com/itu-itis24-habilaj22/pose-exercise-classifier.git
cd pose-exercise-classifier
python -m venv .venv
.venv\Scripts\activate
pip install "torch~=2.16.0" --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

The two model files are not in git. They are attached to the
[v0.2.0-baseline release](https://github.com/itu-itis24-habilaj22/pose-exercise-classifier/releases/tag/v0.2.0-baseline);
download them into `models/`:

```powershell
gh release download v0.2.0-baseline --dir models --pattern "*.task" --pattern "*.pt"
```

For development (tests, linting, notebooks) install `requirements-dev.txt` instead of
`requirements.txt`.

## Usage

```powershell
python src/predict.py data/raw_videos/squat/squat_6.MOV      # exercise + reps for a video
python src/counter_demo.py --exercise squat                  # live rep counter (webcam)
python src/pose_demo.py                                      # live skeleton (webcam)
python -m pytest                                             # tests
```

To rebuild the dataset and retrain the models, see
[How to reproduce](docs/ML_MODEL_DOCS.md#7-how-to-reproduce).

## Dataset

Kaggle "Workout/Exercises Video" (hasyimabdillah): 147 videos of squats, push-ups and
barbell biceps curls, 133 kept after a pose quality check. Videos and extracted poses are
not committed to the repository (`data/` is git-ignored).

## Project structure

```
backend/                 Flask API (run: python -m backend.app)
  app.py                 app factory, CORS, init-db command
  config.py, db.py       settings from .env, SQLAlchemy
  auth.py                bcrypt passwords, JWT tokens, login/premium checks
  ml_engine.py           live detection sessions (MediaPipe + LSTM + rep counters)
  models/                users, exercises, workouts, exercise history
  routes/                health, auth, exercises, workouts, history/stats, detection
src/                     ML pipeline (also used by the backend)
  pose_demo.py           pose detection and skeleton drawing (live demo)
  counter_demo.py        rep counter measurements (live demo)
  predict.py             full pipeline: video -> exercise + reps
  features.py            joint angles, wrist height, keypoint normalization
  rep_counter.py         rep counting with two thresholds; per-exercise settings
  copy_dataset.py        copy the three exercises from the Kaggle zip
  extract_poses.py       video -> keypoints CSV (one row per frame)
  check_quality.py       per-video detection / visibility check
  make_sequences.py      kept videos -> 30-frame training sequences
  train_classifier.py    Random Forest baseline
  train_lstm.py          LSTM classifier (used model)
  benchmark_speed.py     time per frame of each pipeline step
scripts/exploration/     learning and exploration scripts from Phase 1 (OpenCV basics,
                         video summary, pose plots); not part of the app
tests/                   pytest; file names carry the requirement ID (test_fr06_auth.py)
  fixtures/videos/       short clips I recorded for the end-to-end tests
notebooks/               classifier training notebook with results
docs/                    requirements, WBS, ML model docs, API docs, Postman collection
.github/                 CI workflow (lint, test, dependency-scan) and PR template
models/                  model files (git-ignored; download from the v0.2.0-baseline release)
data/                    videos, poses, sequences (git-ignored)
```

## References

1. Bazarevsky et al., *BlazePose: On-device Real-time Body Pose Tracking*, 2020.
2. Hochreiter and Schmidhuber, *Long Short-Term Memory*, Neural Computation, 1997.
