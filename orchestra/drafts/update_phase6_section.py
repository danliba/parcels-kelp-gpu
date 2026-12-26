"""Update the Phase 6 section of ORCHESTRA.md to MERGE_SPEC v1.99 and the 2026-12-17 re-plan (D-276..D-291); human only.

Usage: python3 -I orchestra/drafts/update_phase6_section.py <ORCHESTRA.md> [--check]

Applies the exact replacements below, all or nothing: every OLD text must occur exactly once, else nothing is written.
With --check it only reports whether every OLD text is found exactly once and writes nothing.
"""
import sys

V_OLD = "v1.82-v1.96"
V_NEW = "v1.82-v1.99"

G64_ROW = (
    "| G6.4 | P | Vertical random walk (Visser, with the dKz/dz term): constant Kz with an exactly zero correction; Kz "
    "file cleaning (fill = land, negatives → 0), interpolation, sub-steps, RNG keys, the boundary rule (perfect "
    "reflection); Visser's well-mixed test with synthetic Kz files (rel 0.07), including a test that the naive scheme "
    "fails |\n"
)
G64B_ROW = (
    "| G6.4b | R | Report only, never gates: Visser's well-mixed test over a small sweep of sub-step settings (test "
    "settings, linear Kz interpolation), one error value per setting; evidence for the human's production values once "
    "the real NEMO Kz file is in (D-276 Q4, D-278, D-280) |\n"
)

BUILD_OLD = """\
- Step 4 (BUILD) is incremental, in this order, **one task merged before the next starts**: (1) temperature
  sampling; (2) stage, age, length, growth, lethal temperature, death records, output columns and checkpoint;
  (3) sunrise / sunset table and diel vertical migration; (4) vertical random walk with constant Kz, then the Kz file
  option on synthetic files; (5) corrected W (Wc: continuity + fixw) everywhere; (6) the October 2013 Exp A/B
  prototype (Exp A/B defined by the human before this task, D-268 (2)); (7) the recruitment script, the Ichthyop
  runs and the comparison. A task may be split into an integration part and a numerics part; both are merged before
  the next task starts.
"""
BUILD_NEW = """\
- Step 4 (BUILD) is incremental, in two milestones (re-plan 2026-12-17, D-281); each task (or merged pair) is merged
  before the next starts. **Milestone 1 ("first view"):** finish CP2; then tasks (1) temperature sampling and
  (2) stage, age, length, growth, lethal temperature, death records, output columns and checkpoint, merged together;
  then (3) sunrise / sunset table and diel vertical migration; then (6) an October 2013 prototype with Exp B only
  (release polygon 14–18.5°S, 100–150 nm offshore, 0–50 m, 20k larvae per day, vertical mixing off). Exp A waits
  until the human has defined it. **Milestone 2:** (4) vertical random walk with constant Kz, then the Kz file option
  on synthetic files; (5) corrected W (Wc: continuity + fixw) everywhere; (7) the recruitment script, the Ichthyop
  runs and the comparison; then gate P6. A task may be split into an integration part and a numerics part; both are
  merged before the next task starts.
- **Suite policy (D-281).** Each merge runs only the suites the task touches; all suites run once, at gate P6. No
  test or tolerance changes because of this; only when they run. A merge that changes a kernel also runs the existing
  `gpu` suite (D-291 P7).
"""

REPLACEMENTS = [
    ("Phase 6 contract rows " + V_OLD + ",", "Phase 6 contract rows " + V_NEW + ","),
    ("- Step 2 is the Phase 6 contract (MERGE_SPEC " + V_OLD + ").",
     "- Step 2 is the Phase 6 contract (MERGE_SPEC " + V_NEW + ")."),
    ("CP1: the Phase 6 contract (MERGE_SPEC " + V_OLD + ",", "CP1: the Phase 6 contract (MERGE_SPEC " + V_NEW + ","),
    ("Exp A/B (OPEN-P6-17) is the human's and is parked until BUILD task 6.",
     "Exp B is defined for the Milestone 1 prototype (D-281); Exp A (OPEN-P6-17) is the human's and waits until the "
     "human has defined it."),
    (BUILD_OLD, BUILD_NEW),
    (G64_ROW, G64_ROW + G64B_ROW),
    ("| G6.8 | R | Exp A/B prototype:",
     "| G6.8 | R | October 2013 prototype, Exp B (Milestone 1; Exp A once the human defines it):"),
    ("accept the report gates G6.8 and G6.9;", "accept the report gates G6.8 and G6.9 (G6.4b is report only and never gates);"),
    ("their CPU twin, the hooked kernel variant),",
     "their CPU twin, the biology kernel launched right after the unchanged step kernel, D-291 P1),"),
    ("the hooked biology kernel scanned under the math mode;", "the biology kernel scanned under the math mode;"),
    ("is in the merge set of every Phase 6 BUILD\n  task from task 1 on, next to the unchanged P2-P5c gates.",
     "is in the merge set of every Phase 6 BUILD\n  task that changes the run path or the kernels (D-288); the P2-P5c gates stay unchanged."),
]


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3) or (len(argv) == 3 and argv[2] != "--check"):
        print(__doc__)
        return 2
    target = argv[1]
    doc = open(target, encoding="utf-8").read()
    bad = [(i + 1, doc.count(old)) for i, (old, _) in enumerate(REPLACEMENTS) if doc.count(old) != 1]
    if bad:
        for i, n in bad:
            print(f"replacement {i}: OLD text found {n} times (need 1)")
        print("refused (nothing written)")
        return 1
    if len(argv) == 3:
        print(f"check OK: all {len(REPLACEMENTS)} OLD texts found exactly once; nothing written")
        return 0
    for old, new in REPLACEMENTS:
        doc = doc.replace(old, new, 1)
    if V_OLD in doc:
        print(f"refused (nothing written): '{V_OLD}' still present after the replacements")
        return 1
    with open(target, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"updated {target}: {len(REPLACEMENTS)} replacements")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
