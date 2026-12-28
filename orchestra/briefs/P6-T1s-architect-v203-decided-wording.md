# P6-T1s architect: v2.03, wording that only applies decisions already given
Read orchestra/briefs/_phase6.md, D-298, D-307 to D-313, and the reports P6-T1q, P6-T1r, P6-T2q, P6-T2t, P6-T2u, P6-T2v, P6-B4n first.

**Goal.** A small contract edit that applies given decisions and nothing else (the human's advance approval, D-310).
**Start.** In your worktree: branch p6-v203 at the tip of p6-v202 (8266c00f).
**Write.** orchestra/contracts/MERGE_SPEC.md, tolerances.yaml, gates.yaml.
**Edits**
1. v2.02 and temperature_linear: PROPOSED becomes in force, with the reasons D-310, D-311, D-313 (the 1.0e-12 limit: approved before any result). The
   value 1.0e-12 and every other number stay.
2. VG7 wording: T1 as answered in D-309.
3. gates.yaml, G6.5 file list: T2 as answered in D-309 (the run-path files). Mark that they come with tasks 3 and 4 if the files are not on main.
4. The sentence of RW2 / KZ5: R3 as answered in D-309.
5. BC1: the key order aligned with IF5 (6). No key, type or refusal changes.
6. BS12: the rewording of D-298 Q4.
7. The two retired tests (P6-T2v): any gate or test map that still names them says retired, D-308 / D-312.
**Rule.** If the decision's text and the contract do not fit together, or an edit would need a new choice: leave that item out and list it. No
tolerance, no gate limit and no behaviour changes. No src/, no tests/, no freeze.
**Report** (final message): commit, each edit with its lines (old and new text), left-out items, YAML parses yes or no. No co-author trailer, no
push. After a guard refusal: log it, never retry another way.
