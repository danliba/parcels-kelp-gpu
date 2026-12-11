# P5-T1y — architect — contract rule for a reader thread that does not leave (D-213)
**Goal.** Amend RT4 and CX5 (dated note, reason D-213) so that: a `parcels-kelp-prefetch` thread still alive after the
bounded join (READER_JOIN_TIMEOUT_S = 120 s, P5-B4 d3e9c914) at the end of a set's life is an ERROR, never a warning;
and the GPU context is never closed while such a thread may still write into pinned staging memory. Specify:
(1) what the finalizer does on timeout (it runs in gc / atexit and cannot raise into the caller): e.g. log at ERROR
naming the thread, the set and D-213, and record the thread in a process-wide registry;
(2) a library function (name, module, signature, exception type and message) that raises if any reader thread is still
alive (registered stuck or not yet joined), and that every closer must call before `numba.cuda.close()`: the gpu and
stream session fixtures (CX5) and any library path; plus whether library GPU entry points (setup of a new set,
ensure_live_context) must raise while a stuck thread exists;
(3) behaviour at interpreter exit with a stuck thread (loud stderr message and non-zero exit status, or state why not);
(4) tests: a stuck-thread test (how to make a reader block without instrumentation the human refused: e.g. a fake ds
whose read blocks on an Event, via public seams only) and the fixture check. If item (2) adds a public name, say whether
interfaces.py needs a stub (remember D-205: a stub absent from src breaks `import parcels`; if so, state that the stub
lands with the build).
**Files to read.** MERGE_SPEC RT3, RT4, CX5, AS4, DM6; DECISIONS D-104, D-134, D-210, D-212, D-213;
orchestra/reports/P5-B4-integration-engineer.md; `git diff main...d3e9c914`; tests/contract/gpu/conftest.py,
tests/contract/stream/conftest.py; src/parcels/gpu/cuda/_context.py.
**Files you may write.** orchestra/contracts/MERGE_SPEC.md, gates.yaml (gate/test rows only). No tolerances, no
interfaces.py edits (propose any stub as a diff in your report instead).
**Out of scope.** Code, tests. Anything you cannot settle: list as OPEN with options and a recommendation.
**Report.** orchestra/reports/P5-T1y-architect.md (section 8), with the exact new text.
