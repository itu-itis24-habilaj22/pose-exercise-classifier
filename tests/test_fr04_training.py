"""FR-04: train the exercise classifiers (Random Forest baseline and LSTM).

The real training data comes from the Kaggle videos, which are not in the repo, so these tests
train on a tiny made-up dataset where each "exercise" is easy to tell apart. They check that the
scripts run from start to end and save a model that works, not how accurate the real model is
(that is NFR-01, measured by the scripts themselves).
"""
import sys

import joblib
import numpy as np
import pytest
import torch

import train_classifier
import train_lstm
from train_classifier import load_sequences, summary_features
from train_lstm import ExerciseLSTM, load_lstm, predict, train_model

CLASSES = ["curl", "pushup", "squat"]


def fake_dataset(videos_per_class=3, windows_per_video=4, seed=0):
    """Sequences like make_sequences.py saves: exercise k has values around k, plus noise."""
    rng = np.random.default_rng(seed)
    X, y, videos = [], [], []
    for k, name in enumerate(CLASSES):
        for v in range(videos_per_class):
            for _ in range(windows_per_video):
                X.append(k + 0.1 * rng.standard_normal((30, 66)))
                y.append(k)
                videos.append(f"{name}_{v}")
    return np.array(X, dtype=np.float32), np.array(y), np.array(videos)


@pytest.fixture
def sequences_file(tmp_path):
    X, y, videos = fake_dataset()
    path = tmp_path / "sequences.npz"
    # Saved the same way as make_sequences.py, so class names come back as numpy strings.
    np.savez(path, X=X, y=y, video=videos, classes=np.array(CLASSES))
    return path


def run_main(monkeypatch, script, *args):
    monkeypatch.setattr(sys, "argv", ["script.py", *map(str, args)])
    script.main()


def test_load_sequences_gives_plain_class_names(sequences_file):
    X, y, videos, classes = load_sequences(sequences_file)
    assert X.shape == (36, 30, 66) and len(y) == len(videos) == 36
    # Plain str, not numpy strings: torch.load(weights_only=True) refuses numpy objects.
    assert classes == CLASSES and all(type(name) is str for name in classes)


def test_summary_features_are_mean_std_min_max():
    X = np.array([[[1.0, 10.0], [3.0, 30.0]]])  # 1 sequence, 2 frames, 2 values
    np.testing.assert_allclose(summary_features(X),
                               [[2.0, 20.0, 1.0, 10.0, 1.0, 10.0, 3.0, 30.0]])


def test_lstm_gives_one_score_per_exercise():
    model = ExerciseLSTM(n_features=66, n_classes=3)
    assert model(torch.zeros((5, 30, 66))).shape == (5, 3)


def test_lstm_learns_the_made_up_exercises():
    X, y, _ = fake_dataset()
    model = train_model(X, y, n_classes=3, epochs=40, verbose=False)

    assert len(model.loss_history) == 40
    assert model.loss_history[-1] < model.loss_history[0] / 2
    assert (predict(model, X) == y).all()


def test_random_forest_script_saves_a_working_model(monkeypatch, capsys, sequences_file,
                                                    tmp_path):
    output = tmp_path / "models" / "rf.joblib"

    run_main(monkeypatch, train_classifier, "--data", sequences_file, "--output", output)

    out = capsys.readouterr().out
    assert "Test accuracy: 100.0%" in out
    assert "Accuracy on each of the 3 video splits" in out
    saved = joblib.load(output)
    assert saved["classes"] == CLASSES
    X, y, _ = fake_dataset(seed=1)  # new sequences the model has not seen
    assert (saved["model"].predict(summary_features(X)) == y).all()


def test_lstm_script_saves_a_model_that_loads_again(monkeypatch, capsys, sequences_file,
                                                    tmp_path):
    output = tmp_path / "models" / "lstm.pt"

    run_main(monkeypatch, train_lstm, "--data", sequences_file, "--output", output)

    out = capsys.readouterr().out
    assert "Test accuracy:" in out and "Training final model on all videos" in out
    model, classes = load_lstm(output)  # load_lstm uses torch.load's safe mode
    assert classes == CLASSES
    X, y, _ = fake_dataset(seed=1)
    assert (predict(model, X) == y).all()
