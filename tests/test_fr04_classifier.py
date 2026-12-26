"""FR-04: recognize the exercise from pose sequences (the LSTM and the prediction script)."""
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

from backend.ml_engine import models_available
from predict import DEFAULT_CLASSIFIER, analyze_video, classify, count_reps
from rep_trace import explain_reps
from train_lstm import load_lstm

VIDEOS = Path(__file__).resolve().parent / "fixtures" / "videos"

pytestmark = pytest.mark.skipif(not models_available(),
                                reason="needs the model files in models/ (see README)")


@pytest.fixture(scope="module")
def lstm():
    return load_lstm(DEFAULT_CLASSIFIER)


def test_model_knows_the_three_exercises(lstm):
    model, classes = lstm
    assert classes == ["curl", "pushup", "squat"]
    # A batch of 4 sequences of 30 frames x 66 values gives one score per exercise.
    with torch.no_grad():
        scores = model(torch.zeros((4, 30, 66), dtype=torch.float32))
    assert scores.shape == (4, 3)


def test_no_person_means_no_answer(lstm):
    model, classes = lstm
    keypoints = np.full((60, 33, 4), np.nan)
    assert classify(keypoints, 16 / 9, model, classes) == (None, {})


@pytest.mark.parametrize("video, exercise, reps", [
    ("pushup_1.mp4", "pushup", 5),
    pytest.param(
        "pushup_1_full.mp4", "pushup", 5,  # with getting up at the end (WBS-R.5.2)
        marks=pytest.mark.xfail(
            sys.platform == "linux", strict=True,
            reason="Known bug WBS-R.5.4: on Linux MediaPipe misreads the elbow as bent (64 deg) "
                   "for 4 frames while getting up, which counts a 6th push-up. Needs a posture "
                   "check. strict: once it passes, remove this mark.")),
    ("curl_1.mp4", "curl", 5),
    ("squat_1.mp4", "squat", 4),
    ("squat_2.mp4", "squat", 5),  # shallow squats (WBS-R.5.1)
])
def test_prediction_script_on_my_clips(lstm, video, exercise, reps):
    # The same steps as `python src/predict.py VIDEO`: every 30-frame sequence votes.
    model, classes = lstm
    keypoints, aspect_ratio, values = analyze_video(VIDEOS / video)
    predicted, votes = classify(keypoints, aspect_ratio, model, classes)
    assert predicted == exercise
    assert votes[exercise] > sum(votes.values()) / 2  # a clear majority, not just the most
    assert count_reps(values[exercise], exercise) == reps, explain_reps(values[exercise], exercise)
