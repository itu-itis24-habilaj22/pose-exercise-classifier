import io
from pathlib import Path

import cv2
import pytest

from backend.ml_engine import models_available

# Short clips I recorded myself (480p, see tests/fixtures/videos/README.md).
VIDEOS = Path(__file__).resolve().parent / "fixtures" / "videos"

# The model files are not in git. CI downloads them from the v0.2.0-baseline release.
pytestmark = pytest.mark.skipif(not models_available(),
                                reason="needs the model files in models/ (see README)")


@pytest.fixture
def auth(client):
    body = {"username": "faby", "email": "faby@example.com", "password": "password123"}
    token = client.post("/api/auth/signup", json=body).get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


def start(client, auth, exercise=None):
    response = client.post("/api/detect/sessions", json={"exercise": exercise}, headers=auth)
    assert response.status_code == 201
    return response.get_json()["session_id"]


def send(client, auth, session_id, image_bytes):
    return client.post(f"/api/detect/sessions/{session_id}/frames", headers=auth,
                       data={"frame": (io.BytesIO(image_bytes), "frame.jpg")},
                       content_type="multipart/form-data")


def stream_video(client, auth, session_id, video):
    """Send every frame of a video as a JPEG, like the website would from the camera."""
    cap = cv2.VideoCapture(str(video))
    assert cap.isOpened(), f"could not open {video}"
    result = None
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        response = send(client, auth, session_id, cv2.imencode(".jpg", frame)[1].tobytes())
        assert response.status_code == 200
        result = response.get_json()["result"]
    cap.release()
    return result


def test_detect_needs_login(client):
    assert client.post("/api/detect/sessions", json={}).status_code == 401


def test_unknown_exercise_is_rejected(client, auth):
    response = client.post("/api/detect/sessions", json={"exercise": "burpee"}, headers=auth)
    assert response.status_code == 400


def test_bad_frames_are_rejected(client, auth):
    session_id = start(client, auth)
    assert send(client, auth, session_id, b"not an image").status_code == 400
    no_file = client.post(f"/api/detect/sessions/{session_id}/frames", headers=auth)
    assert no_file.status_code == 400


def test_sessions_are_private(client, auth):
    session_id = start(client, auth)
    body = {"username": "other", "email": "other@example.com", "password": "password123"}
    other_token = client.post("/api/auth/signup", json=body).get_json()["token"]
    other = {"Authorization": f"Bearer {other_token}"}
    assert send(client, other, session_id, b"x").status_code == 404
    assert client.delete(f"/api/detect/sessions/{session_id}", headers=other).status_code == 404


def test_end_session_returns_summary_then_session_is_gone(client, auth):
    session_id = start(client, auth, "squat")
    ended = client.delete(f"/api/detect/sessions/{session_id}", headers=auth)
    assert ended.status_code == 200
    assert ended.get_json()["summary"]["exercise"] == "squat"
    assert client.delete(f"/api/detect/sessions/{session_id}", headers=auth).status_code == 404


@pytest.mark.parametrize("video, exercise, reps", [
    ("pushup_1.mp4", "pushup", 5),
    ("pushup_1_full.mp4", "pushup", 5),  # with getting up at the end (WBS-R.5.2)
    ("curl_1.mp4", "curl", 5),
    ("squat_1.mp4", "squat", 4),
    ("squat_1_full.mp4", "squat", 4),  # standing still for 4 s at the end (WBS-R.5.3)
    ("squat_2.mp4", "squat", 5),  # shallow squats (WBS-R.5.1)
])
def test_recognizes_exercise_and_counts_reps(client, auth, video, exercise, reps):
    # No exercise chosen: the classifier decides what to count. The rep counts are
    # what I counted myself while recording.
    session_id = start(client, auth)
    result = stream_video(client, auth, session_id, VIDEOS / video)
    assert result["detected_exercise"] == exercise
    assert result["counted_exercise"] == exercise
    assert result["reps"] == reps
    assert len(result["landmarks"]) == 33
    summary = client.delete(f"/api/detect/sessions/{session_id}", headers=auth).get_json()
    assert summary["summary"]["exercise"] == exercise  # this is what gets saved to history
    assert summary["summary"]["reps"] == reps
