# Test clips

Short clips I recorded of myself for the end-to-end tests (`test_fr04_classifier.py` and
`test_fr10_detection.py`). They replace the Kaggle dataset videos, which are not in the
repository and can't be published here (the dataset is CC BY-NC-SA 4.0 and its videos come
mostly from YouTube).

| File | Exercise | Reps (counted by me) | Length |
|---|---|---|---|
| `curl_1.mp4` | bicep curl | 5 | 11.5 s |
| `pushup_1.mp4` | push-up | 5 | 8.5 s |
| `pushup_1_full.mp4` | push-up, including getting up at the end | 5 | 9.0 s |
| `squat_1.mp4` | squat | 4 | 10.3 s |
| `squat_1_full.mp4` | squat, standing still for 4 s at the end | 4 | 13.1 s |
| `squat_2.mp4` | squat, the first three shallow | 5 | 12.7 s |

They are scaled down to 480p and encoded with H.264 at 30 fps (the original frame rate),
without audio and without the phone's metadata, so each one is about 1 MB:

```
ffmpeg -i ORIGINAL -t SECONDS -vf "scale=-2:480" -c:v libx264 -crf 28 -preset slow -pix_fmt yuv420p -an -map_metadata -1 -movflags +faststart OUTPUT.mp4
```

`pushup_1.mp4`, `squat_1.mp4` and `squat_2.mp4` are cut shortly after the last rep, because
getting up or standing still at the end caused problems. Each problem got its own fix and
test clip (see `docs/WBS.md`): `squat_2.mp4` for shallow squats (WBS-R.5.1) and
`pushup_1_full.mp4` for a one-frame glitch when getting up (WBS-R.5.2) and
`squat_1_full.mp4` for the exercise switching to curl while standing still (WBS-R.5.3).
With MediaPipe 1.5 the getting-up moment in `pushup_1_full.mp4` is misread for longer, which
is still open (WBS-R.5.4).
