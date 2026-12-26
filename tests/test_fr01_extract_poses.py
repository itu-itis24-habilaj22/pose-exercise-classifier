"""FR-01: extract pose keypoints from a video and save them as a CSV table."""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

import extract_poses
from extract_poses import (
    KEYPOINT_COLUMNS,
    extract_keypoints,
    find_videos,
    keypoints_to_table,
    load_keypoints,
)
from pose_demo import DEFAULT_MODEL

VIDEOS = Path(__file__).resolve().parent / "fixtures" / "videos"

needs_pose_model = pytest.mark.skipif(not Path(DEFAULT_MODEL).exists(),
                                      reason="needs models/pose_landmarker_full.task (see README)")


@pytest.fixture(scope="module")
def short_clip(tmp_path_factory):
    """The first 20 frames of my push-up clip, so the tests that run MediaPipe stay fast."""
    path = tmp_path_factory.mktemp("clip") / "short.mp4"
    source = cv2.VideoCapture(str(VIDEOS / "pushup_1.mp4"))
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30, (854, 480))
    for _ in range(20):
        ok, frame = source.read()
        assert ok
        writer.write(frame)
    writer.release()
    source.release()
    return path


def run_main(monkeypatch, *args):
    """Run the script's main() as if it was started from the command line."""
    monkeypatch.setattr(sys, "argv", ["extract_poses.py", *map(str, args)])
    extract_poses.main()


def test_table_has_one_row_per_frame_and_reads_back_the_same():
    keypoints = np.random.default_rng(0).random((5, 33, 4))
    keypoints[2] = np.nan  # a frame where nobody was detected

    table = keypoints_to_table(keypoints, fps=25, size=(1280, 720))

    assert list(table.columns[:4]) == ["frame", "time_s", "image_width", "image_height"]
    assert list(table.columns[4:]) == KEYPOINT_COLUMNS
    assert len(KEYPOINT_COLUMNS) == 33 * 4
    assert table["time_s"].tolist() == [0.0, 0.04, 0.08, 0.12, 0.16]
    assert (table["image_width"] == 1280).all() and (table["image_height"] == 720).all()
    assert table.loc[2, KEYPOINT_COLUMNS].isna().all()  # the empty frame is kept, not dropped


def test_csv_round_trip(tmp_path):
    keypoints = np.random.default_rng(1).random((4, 33, 4))
    keypoints[1] = np.nan
    path = tmp_path / "poses.csv"
    keypoints_to_table(keypoints, fps=30, size=(640, 480)).to_csv(path, index=False)

    table, loaded = load_keypoints(path)

    assert len(table) == 4
    np.testing.assert_allclose(loaded, keypoints)  # NaN in the same places too


def test_find_videos_looks_one_folder_deep_and_ignores_other_files(tmp_path):
    for name in ["squat/b.mp4", "squat/a.MOV", "squat/notes.txt", "curl/c.avi", "loose.mp4"]:
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).touch()

    found = [(exercise, path.name) for exercise, path in find_videos(tmp_path)]

    # Sorted, upper-case .MOV counts, the .txt and the video outside a folder do not.
    assert found == [("curl", "c.avi"), ("squat", "a.MOV"), ("squat", "b.mp4")]


@needs_pose_model
def test_extract_keypoints_finds_me_in_my_clip(short_clip):
    keypoints, fps, size = extract_keypoints(short_clip)

    assert keypoints.shape == (20, 33, 4)
    assert fps == 30
    assert size == (854, 480)
    detected = ~np.isnan(keypoints[:, 0, 0])
    assert detected.all()
    visibility = keypoints[..., 3]
    assert ((visibility >= 0) & (visibility <= 1)).all()


@needs_pose_model
def test_one_video_is_saved_as_csv(monkeypatch, capsys, short_clip, tmp_path):
    output = tmp_path / "out" / "short.csv"  # the folder does not exist yet

    run_main(monkeypatch, short_clip, "--output", output)

    table, keypoints = load_keypoints(output)
    assert len(table) == 20 and keypoints.shape == (20, 33, 4)
    assert "Person detected in 20/20 frames (100%)" in capsys.readouterr().out


@needs_pose_model
def test_folder_mode_saves_one_csv_per_video_and_skips_finished_ones(
        monkeypatch, capsys, short_clip, tmp_path):
    videos = tmp_path / "raw_videos"
    (videos / "pushup").mkdir(parents=True)
    (videos / "pushup" / "new.mp4").write_bytes(short_clip.read_bytes())
    (videos / "pushup" / "done.mp4").write_bytes(short_clip.read_bytes())
    poses = tmp_path / "poses"
    (poses / "pushup").mkdir(parents=True)
    (poses / "pushup" / "done.csv").write_text("already extracted")

    run_main(monkeypatch, videos, "--output", poses)

    out = capsys.readouterr().out
    assert "pushup/done.mp4: already done, skipping" in out
    assert "pushup/new.mp4: person in 20/20 frames (100%)" in out
    assert (poses / "pushup" / "done.csv").read_text() == "already extracted"  # not redone
    table, _ = load_keypoints(poses / "pushup" / "new.csv")
    assert len(table) == 20


def test_missing_path_stops_with_a_message(monkeypatch, tmp_path):
    with pytest.raises(SystemExit, match="not found"):
        run_main(monkeypatch, tmp_path / "nothing_here")


def test_folder_without_videos_stops_with_a_message(monkeypatch, tmp_path):
    (tmp_path / "squat").mkdir()
    with pytest.raises(SystemExit, match="No videos found"):
        run_main(monkeypatch, tmp_path)


def test_file_that_is_not_a_video_stops_with_a_message(tmp_path):
    broken = tmp_path / "broken.mp4"
    broken.write_text("not a video")
    with pytest.raises(SystemExit, match="Could not open video"):
        extract_keypoints(broken)
