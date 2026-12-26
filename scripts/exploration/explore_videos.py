"""Summarize a folder of exercise videos: resolution, FPS, length, orientation.

Expects one subfolder per exercise, e.g. data/raw_videos/squat/*.mp4.

Usage (from the project root, with .venv activated):
    python scripts/exploration/explore_videos.py
    python scripts/exploration/explore_videos.py --folder data/raw_videos
"""

import argparse
import sys
from pathlib import Path

# This script lives in scripts/exploration/; the project code it uses is in src/.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import cv2  # noqa: E402
import pandas as pd  # noqa: E402

from extract_poses import find_videos  # noqa: E402
from pose_demo import PROJECT_ROOT  # noqa: E402


def video_info(path):
    """Read a video's properties from its header, without decoding every frame."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return {"readable": False}
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return {
        "readable": True,
        "width": width,
        "height": height,
        "orientation": "portrait" if height > width else "landscape",
        "fps": round(fps, 1),
        "frames": frames,
        "seconds": round(frames / fps, 1) if fps else None,
    }


def main():
    parser = argparse.ArgumentParser(description="Summarize exercise videos")
    parser.add_argument("--folder", type=Path, default=PROJECT_ROOT / "data" / "raw_videos")
    args = parser.parse_args()

    rows = []
    for exercise, path in find_videos(args.folder):
        rows.append({"exercise": exercise, "file": path.name,
                     "size_mb": round(path.stat().st_size / 1e6, 1), **video_info(path)})
    if not rows:
        raise SystemExit(f"No videos found in {args.folder}/<exercise>/")

    table = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(table.to_string(index=False))

    unreadable = table[~table["readable"]]
    if len(unreadable):
        print(f"\nWARNING: OpenCV could not open {len(unreadable)} file(s):",
              ", ".join(unreadable["file"]))

    readable = table[table["readable"]]
    print("\nPer exercise:")
    summary = readable.groupby("exercise").agg(
        videos=("file", "count"),
        total_seconds=("seconds", "sum"),
        shortest_s=("seconds", "min"),
        longest_s=("seconds", "max"),
        portrait=("orientation", lambda o: (o == "portrait").sum()),
    )
    print(summary.to_string())
    print(f"\nTotal: {len(readable)} videos, {readable['seconds'].sum() / 60:.1f} minutes")


if __name__ == "__main__":
    main()
