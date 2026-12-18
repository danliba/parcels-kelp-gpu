# P6-T2g test-engineer report: fixture root -> golden, final stub check, tests manifest FROZEN (CP2, D-286)
Brief: briefs/P6-T2g-test-engineer-freeze.md · Saved by the conductor (condensed).
- **_biolib.py:** P6_FIXTURE_ROOT = ~/data/golden/p6 ("Golden (switched at CP2, D-286)"); _bglib follows it. Two other
  comments still say "staging" (_biolib ~l. 613, _bglib l. 35-39). They were left, as the brief limited the change.
- **YAML:** a one-liner naming gates.yaml was refused by the guard (rule /orchestra/contracts/). It was not worked
  around. Instead the existing loaders were used:
  - `_biolib._tolerances()` returns the P6 gates G6.1-G6.10, including G6.4b;
  - `check.load_suites()` returns 12 suites, and `suite_is_gpu('biogpu')` is True.
  - Result: both parse, P6 present (a loader-level check).
- **Stub failures**, identical to P6-T2f:
  - bio 219: stub 182, assert 18, code 19, other 0, passed 0 (bio/0000000047);
  - biogpu 55: stub 39, assert 11, other 0, 4 skips (G6.7 F-PROTO), 1 fixture-only pass (biogpu/0000000048).
- **Freeze:** `verify_manifests.py freeze tests` -> "froze 212 files into tests/MANIFEST.sha256".
- **Check:** 71 problems, all "golden: not in manifest p6/..." (the human's golden freeze is pending). No other
  mismatch; the conductor re-checked.
Cost: 25,840 tokens, 14 tool uses, 225.5 s (agent usage).
