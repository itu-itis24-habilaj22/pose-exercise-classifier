import sys

import numpy as np
import pandas as pd

import make_sequences
from extract_poses import LANDMARK_NAMES, keypoints_to_table
from make_sequences import fill_short_gaps, make_windows, pose_features
from train_classifier import split_by_video

LEFT_HIP = LANDMARK_NAMES.index("left_hip")
RIGHT_HIP = LANDMARK_NAMES.index("right_hip")


def fake_poses(frames, seed=0, gap=None):
    """A pose table like extract_poses.py writes, with random landmark positions.

    `gap` is a (start, end) range of frames where nobody was detected.
    """
    keypoints = np.random.default_rng(seed).random((frames, 33, 4))
    if gap:
        keypoints[gap[0]:gap[1]] = np.nan
    return keypoints_to_table(keypoints, fps=30, size=(1280, 720))


def test_short_gap_is_interpolated():
    features = np.arange(10, dtype=float).reshape(10, 1)
    features[3:5] = np.nan
    np.testing.assert_allclose(fill_short_gaps(features, max_gap=5)[:, 0], np.arange(10))


def test_long_gap_and_edge_gaps_stay_missing():
    features = np.arange(20, dtype=float).reshape(20, 1)
    features[0] = np.nan       # at the start: nothing before it
    features[5:12] = np.nan    # 7 frames: too long
    features[19] = np.nan      # at the end: nothing after it
    filled = fill_short_gaps(features, max_gap=5)
    assert np.isnan(filled[[0, 5, 11, 19], 0]).all()
    assert filled[4, 0] == 4 and filled[12, 0] == 12


def test_window_count_and_shape():
    features = np.arange(100 * 2, dtype=float).reshape(100, 2)
    windows = make_windows(features, length=30, stride=15)
    # starts at 0, 15, 30, 45, 60 (75 would end past frame 100)
    assert windows.shape == (5, 30, 2)
    assert windows[1, 0, 0] == features[15, 0]


def test_windows_with_missing_frames_are_skipped():
    features = np.zeros((60, 2))
    features[5] = np.nan  # only in the first window (frames 0-29)
    windows = make_windows(features, length=30, stride=15)
    assert len(windows) == 2  # starts 15 and 30 survive, 0 is dropped


def test_video_shorter_than_one_window():
    windows = make_windows(np.zeros((10, 2)), length=30, stride=15)
    assert windows.shape == (0, 30, 2)


def test_pose_features_are_66_normalized_numbers_per_frame():
    table = fake_poses(12)
    keypoints = table.iloc[:, 4:].to_numpy().reshape(12, 33, 4)

    features = pose_features(table, keypoints)

    assert features.shape == (12, 66)  # x and y of 33 landmarks, no z or visibility
    # Normalized means hip-centered: the two hips are on opposite sides of (0, 0).
    hips_x = features[:, [2 * LEFT_HIP, 2 * RIGHT_HIP]]
    np.testing.assert_allclose(hips_x.sum(axis=1), 0, atol=1e-9)


def test_kept_videos_become_labeled_sequences(monkeypatch, capsys, tmp_path):
    poses = tmp_path / "poses"
    videos = {  # name: (exercise, frames, keep, frames without a person)
        "squat_1": ("squat", 60, True, (20, 23)),  # short gap: filled, still 3 windows
        "curl_1": ("curl", 45, True, None),
        "squat_2": ("squat", 90, False, None),     # removed by the quality check
    }
    for seed, (name, (exercise, frames, _, gap)) in enumerate(videos.items()):
        (poses / exercise).mkdir(parents=True, exist_ok=True)
        fake_poses(frames, seed, gap).to_csv(poses / exercise / f"{name}.csv", index=False)
    pd.DataFrame([{"exercise": e, "video": name, "keep": keep}
                  for name, (e, _, keep, _) in videos.items()]
                 ).to_csv(poses / "quality.csv", index=False)
    output = tmp_path / "sequences.npz"

    monkeypatch.setattr(sys, "argv", ["make_sequences.py", "--poses", str(poses),
                                      "--output", str(output)])
    make_sequences.main()

    data = np.load(output)
    assert data["classes"].tolist() == ["curl", "squat"]
    # 60 frames give windows starting at 0, 15, 30; 45 frames give 0 and 15.
    assert data["X"].shape == (5, 30, 66)
    assert data["X"].dtype == np.float32
    assert not np.isnan(data["X"]).any()
    assert data["y"].tolist() == [1, 1, 1, 0, 0]
    assert data["video"].tolist() == ["squat_1"] * 3 + ["curl_1"] * 2  # never squat_2
    assert "X shape: (5, 30, 66)" in capsys.readouterr().out


def test_train_and_test_never_share_a_video():
    # 3 exercises x 6 videos, each cut into 5 overlapping windows.
    y = np.repeat([0, 1, 2], 30)
    videos = np.array([f"{label}_{n // 5}" for label, n in zip(y, range(90))])

    splits = list(split_by_video(y, videos, n_splits=3))

    assert len(splits) == 3
    for train, test in splits:
        assert not set(videos[train]) & set(videos[test])  # no video on both sides
        assert set(y[test]) == {0, 1, 2}  # every exercise is in every test part
        assert len(set(videos[test])) == 6  # a third of the 18 videos
    # Together the test parts hold every window exactly once.
    assert sorted(np.concatenate([test for _, test in splits]).tolist()) == list(range(90))
