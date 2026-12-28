# P6-T2z: expected test ids of bio and biogpu, refreeze (test-engineer, 2026-12-28; saved by the conductor)
Main checkout, on 26f14571. No test edit, no guard refusals.
1. `verify_manifests.py check`: the 7 expected lines (4 changed biogpu files of P6-T2x, 3 new golden files of F-PROTO).
2. `check.py freeze-ids bio biogpu`: bio 232 ids, biogpu 68 ids (the first id files of these suites).
3. `verify_manifests.py freeze tests`: "froze 218 files".
4. `verify_manifests.py check`: only the 3 golden lines remain; they go with the human's golden freeze (STATUS item 9).
Cost: 14,760 tokens, 6 tool uses, 105.0 s.
