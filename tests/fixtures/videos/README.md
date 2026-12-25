# Test clips

Short clips I recorded of myself for the end-to-end tests (`test_fr04_classifier.py` and
`test_fr10_detection.py`). They replace the Kaggle dataset videos, which are not in the
repository and can't be published here (the dataset is CC BY-NC-SA 4.0 and its videos come
mostly from YouTube).

| File | Exercise | Reps (counted by me) | Length |
|---|---|---|---|
| `curl_1.mp4` | bicep curl | 5 | 11.5 s |
| `pushup_1.mp4` | push-up | 5 | 8.5 s |
| `squat_1.mp4` | squat | 4 | 10.3 s |

They are scaled down to 480p and encoded with H.264 at 30 fps (the original frame rate),
without audio and without the phone's metadata, so each one is about 1 MB:

```
ffmpeg -i ORIGINAL -t SECONDS -vf "scale=-2:480" -c:v libx264 -crf 28 -preset slow -pix_fmt yuv420p -an -map_metadata -1 -movflags +faststart OUTPUT.mp4
```

The push-up and squat clips are cut shortly after the last rep. On the full recordings the
moment I got up at the end caused problems, which are tracked as separate fixes (see
`docs/WBS.md`).
