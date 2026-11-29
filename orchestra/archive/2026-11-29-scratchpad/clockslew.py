import time
dur = 70.0
t0m = time.monotonic(); t0w = time.time()
prev = t0w - t0m
steps = 0.0
while time.monotonic() - t0m < dur:
    time.sleep(0.02)
    off = time.time() - time.monotonic()
    if abs(off - prev) > 1e-3:
        steps += off - prev
    prev = off
em, ew = time.monotonic() - t0m, time.time() - t0w
print(f"monotonic elapsed {em:.3f} s, wall elapsed {ew:.3f} s, wall/mono {ew/em:.4f}; sum of steps {steps:.3f} s; "
      f"slew between steps {ew - em - steps:.3f} s")
