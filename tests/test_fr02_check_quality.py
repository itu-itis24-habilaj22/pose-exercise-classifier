"""FR-02: decide which dataset videos are good enough to train on (check_quality.py)."""
import sys

import numpy as np
import pandas as pd
import pytest

import check_quality
from check_quality import check_video, joint_visibility
from extract_poses import LANDMARK_NAMES, keypoints_to_table


def fake_poses(frames=10, visibility=0.9, hidden=(), detected=1.0):
    """A pose table like extract_poses.py writes, with made-up numbers.

    Every landmark gets the same visibility, except the joints in `hidden` (for example
    "left_knee"), which get 0.1. Only the first `detected` share of frames has a person.
    """
    keypoints = np.full((frames, 33, 4), 0.5)
    keypoints[..., 3] = visibility
    for name in hidden:
        keypoints[:, LANDMARK_NAMES.index(name), 3] = 0.1
    keypoints[round(frames * detected):] = np.nan
    return keypoints_to_table(keypoints, fps=30, size=(1280, 720))


def save(table, folder, exercise, video):
    path = folder / exercise / f"{video}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False)
    return path


def test_joint_visibility_uses_the_better_side_in_each_frame():
    table = pd.DataFrame({"left_knee_visibility": [0.9, 0.1, 0.2],
                          "right_knee_visibility": [0.1, 0.7, 0.2]})
    # Frame by frame the better side is 0.9, 0.7 and 0.2.
    assert joint_visibility(table, "knee") == pytest.approx(0.6)


def test_good_video_is_kept(tmp_path):
    row = check_video(save(fake_poses(), tmp_path, "squat", "good"), "squat")

    assert row["keep"]
    assert row["problems"] == ""
    assert row["frames"] == 10 and row["detection"] == 1.0
    # The exercise's own joint is checked: the knee for squats.
    assert row["knee_vis"] == pytest.approx(0.9)


def test_one_hidden_side_is_fine(tmp_path):
    # Filmed from the side: the far knee is hidden, but the near one is clear.
    table = fake_poses(hidden=["left_knee"])
    assert check_video(save(table, tmp_path, "squat", "side"), "squat")["keep"]


def test_video_without_knees_is_removed_for_squats(tmp_path):
    table = fake_poses(hidden=["left_knee", "right_knee"])
    row = check_video(save(table, tmp_path, "squat", "no_knees"), "squat")

    assert not row["keep"]
    assert row["problems"] == "knee visibility 0.10"


def test_push_ups_check_the_elbows_not_the_knees(tmp_path):
    table = fake_poses(hidden=["left_knee", "right_knee"])
    row = check_video(save(table, tmp_path, "pushup", "no_knees"), "pushup")

    assert row["keep"]
    assert "knee_vis" not in row and "elbow_vis" in row


def test_video_where_the_person_is_often_missing_is_removed(tmp_path):
    row = check_video(save(fake_poses(detected=0.5), tmp_path, "curl", "half"), "curl")

    assert not row["keep"]
    assert row["problems"] == "detected in 50% of frames"


def test_every_problem_is_listed(tmp_path):
    table = fake_poses(detected=0.5, hidden=["left_hip", "right_hip"])
    row = check_video(save(table, tmp_path, "curl", "bad"), "curl")

    assert row["problems"] == "detected in 50% of frames; hip visibility 0.10"


def test_report_has_one_row_per_video_and_ignores_other_folders(monkeypatch, capsys, tmp_path):
    save(fake_poses(), tmp_path, "squat", "squat_1")
    save(fake_poses(hidden=["left_knee", "right_knee"]), tmp_path, "squat", "squat_2")
    save(fake_poses(), tmp_path, "curl", "curl_1")
    save(fake_poses(), tmp_path, "burpee", "burpee_1")  # not one of our exercises

    monkeypatch.setattr(sys, "argv", ["check_quality.py", "--poses", str(tmp_path)])
    check_quality.main()

    report = pd.read_csv(tmp_path / "quality.csv")
    assert report[["exercise", "video", "keep"]].values.tolist() == [
        ["curl", "curl_1", True],
        ["squat", "squat_1", True],
        ["squat", "squat_2", False],
    ]
    out = capsys.readouterr().out
    assert "squat_2" in out and "knee visibility 0.10" in out
