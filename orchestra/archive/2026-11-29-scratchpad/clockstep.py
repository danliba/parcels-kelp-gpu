import time, datetime as dt
# Sample wall clock against the monotonic clock; report every step of the offset larger than 1 ms.
dur = 75.0
t0m = time.monotonic()
prev_off = time.time() - time.monotonic()
prev_name = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
steps = []
inversions = 0
while time.monotonic() - t0m < dur:
    time.sleep(0.02)
    off = time.time() - time.monotonic()
    name = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    if name < prev_name:
        inversions += 1
    if abs(off - prev_off) > 1e-3:
        steps.append((round(time.monotonic() - t0m, 2), round(off - prev_off, 4)))
    prev_off, prev_name = off, name
print("steps (t_since_start_s, wall-minus-mono change_s):", steps)
print("filename-stamp inversions between consecutive samples:", inversions)
