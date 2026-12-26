"""Explain a rep count in words, for test failure messages.

When a clip gives the wrong number of reps, "6 != 5" alone doesn't say why. This lists
when each rep was counted and every stretch where the value was below the "down"
threshold, so a failing run (for example on GitHub's Linux machine) shows the cause.
"""
from rep_counter import EXERCISES, make_counter


def explain_reps(values, exercise, fps=30):
    down = EXERCISES[exercise]["down"]
    counter = make_counter(exercise)
    counted, dips, dip = [], [], None
    for frame, value in enumerate(values):
        if value is None:
            continue
        if value < down:
            if dip is None:
                dip = [frame, 0, value]
            dip[1] += 1
            dip[2] = min(dip[2], value)
        elif dip is not None:
            dips.append(dip)
            dip = None
        if counter.update(value):
            counted.append(frame)
    if dip is not None:
        dips.append(dip)
    reps = ", ".join(f"{frame / fps:.2f}s" for frame in counted) or "none"
    below = "; ".join(f"{start / fps:.2f}s for {length} frames (lowest {low:.0f})"
                      for start, length, low in dips) or "none"
    return f"{exercise}: reps counted at {reps}. Below {down}: {below}"
