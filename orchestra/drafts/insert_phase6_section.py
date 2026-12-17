"""Insert the approved Phase 6 section into ORCHESTRA.md (D-267 (f)); run by the human only.

Usage: python3 -I orchestra/drafts/insert_phase6_section.py <ORCHESTRA.md> <draft.md>

Copies the text between <!-- BEGIN PHASE 6 SECTION --> and <!-- END PHASE 6 SECTION --> of the draft, unchanged,
to the line before "### Benchmark (at G0.3, G4.6 and at the end)". Refuses if the anchor is not found exactly once,
if the markers are missing, if the section is already present, or if the draft still says "DRAFT r1" inside the
markers. Writes nothing else.
"""
import sys

ANCHOR = "### Benchmark (at G0.3, G4.6 and at the end)\n"
BEGIN = "<!-- BEGIN PHASE 6 SECTION -->\n"
END = "<!-- END PHASE 6 SECTION -->"
TITLE = "### Phase 6 — Larval biology"


def main(target: str, draft: str) -> int:
    doc = open(target, encoding="utf-8").read()
    src = open(draft, encoding="utf-8").read()
    if doc.count(ANCHOR) != 1:
        print(f"refused: anchor found {doc.count(ANCHOR)} times (need 1)")
        return 1
    if TITLE in doc:
        print("refused: Phase 6 section already present")
        return 1
    if src.count(BEGIN) != 1 or src.count(END) != 1:
        print("refused: markers missing or repeated in the draft")
        return 1
    section = src.split(BEGIN, 1)[1].split(END, 1)[0]
    if not section.startswith(TITLE):
        print("refused: section does not start with the Phase 6 title")
        return 1
    if "DRAFT" in section:
        print("refused: the section text still contains 'DRAFT'")
        return 1
    if not section.endswith("\n"):
        section += "\n"
    out = doc.replace(ANCHOR, section + "\n" + ANCHOR, 1)
    open(target, "w", encoding="utf-8").write(out)
    print(f"inserted {section.count(chr(10))} lines before the Benchmark heading")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
