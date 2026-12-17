"""Insert the approved Phase 6 section into ORCHESTRA.md and apply the three edits (D-267 (f), D-270); human only.

Usage: python3 -I orchestra/drafts/insert_phase6_section.py <ORCHESTRA.md> <draft.md>

1. Copies the text between <!-- BEGIN PHASE 6 SECTION --> and <!-- END PHASE 6 SECTION --> of the draft, unchanged,
   to the line before "### Benchmark (at G0.3, G4.6 and at the end)".
2. EDIT 1 and EDIT 2: replace the exact OLD LINE with the NEW LINE (both read from the draft, after the END marker).
3. EDIT 3: insert the NEW PARAGRAPH after the paragraph whose first line starts with the given text.
All checks run first; the file is written once, only if every check passes (all or nothing). Refuses if an anchor or
OLD LINE is not found exactly once, if the section is already present, or if "DRAFT" appears inside the markers.
"""
import sys

ANCHOR = "### Benchmark (at G0.3, G4.6 and at the end)\n"
BEGIN = "<!-- BEGIN PHASE 6 SECTION -->\n"
END = "<!-- END PHASE 6 SECTION -->"
TITLE = "### Phase 6 — Larval biology"


def refuse(msg: str) -> int:
    print(f"refused (nothing written): {msg}")
    return 1


def after(lines: list[str], label: str, start: int) -> tuple[str, int]:
    """Return the line following the first line equal to `label` at or after `start`."""
    for i in range(start, len(lines) - 1):
        if lines[i] == label:
            return lines[i + 1], i + 1
    raise KeyError(label)


def main(target: str, draft: str) -> int:
    doc = open(target, encoding="utf-8").read()
    src = open(draft, encoding="utf-8").read()
    if doc.count(ANCHOR) != 1:
        return refuse(f"Benchmark anchor found {doc.count(ANCHOR)} times (need 1)")
    if TITLE in doc:
        return refuse("Phase 6 section already present")
    if src.count(BEGIN) != 1 or src.count(END) != 1:
        return refuse("markers missing or repeated in the draft")
    section = src.split(BEGIN, 1)[1].split(END, 1)[0]
    if not section.startswith(TITLE):
        return refuse("section does not start with the Phase 6 title")
    if "draft" in section.lower():
        return refuse("the section text still contains 'DRAFT'")
    if not section.endswith("\n"):
        section += "\n"

    tail = src.split(END, 1)[1].splitlines()
    try:
        i1 = tail.index(next(t for t in tail if t.startswith("EDIT 1 ")))
        old1, k = after(tail, "OLD LINE:", i1)
        new1, k = after(tail, "NEW LINE:", k)
        i2 = tail.index(next(t for t in tail if t.startswith("EDIT 2 ")))
        old2, k = after(tail, "OLD LINE:", i2)
        new2, k = after(tail, "NEW LINE:", k)
        i3 = tail.index(next(t for t in tail if t.startswith("EDIT 3 ")))
        start3, k = after(tail, "AFTER PARAGRAPH STARTING:", i3)
        new3, k = after(tail, "NEW PARAGRAPH:", k)
    except (StopIteration, KeyError, ValueError) as exc:
        return refuse(f"edit block not found in the draft ({exc})")

    lines = doc.split("\n")
    for name, old in (("EDIT 1", old1), ("EDIT 2", old2)):
        n = lines.count(old)
        if n != 1:
            return refuse(f"{name} OLD LINE found {n} times (need 1): {old[:70]}")
    starts = [i for i, ln in enumerate(lines) if ln.startswith(start3)]
    if len(starts) != 1:
        return refuse(f"EDIT 3 paragraph start found {len(starts)} times (need 1): {start3}")
    if new3 in lines:
        return refuse("EDIT 3 paragraph already present")

    # all checks passed: apply
    lines[lines.index(old1)] = new1
    lines[lines.index(old2)] = new2
    j = starts[0]
    while j + 1 < len(lines) and lines[j + 1].strip() != "":
        j += 1  # end of that paragraph
    lines[j + 1:j + 1] = ["", new3]
    out = "\n".join(lines).replace(ANCHOR, section + "\n" + ANCHOR, 1)
    open(target, "w", encoding="utf-8").write(out)
    print(f"inserted the Phase 6 section ({section.count(chr(10))} lines) and applied EDIT 1, EDIT 2, EDIT 3")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
