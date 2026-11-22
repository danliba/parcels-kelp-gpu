# P3-T1e — architect — OPEN-47 options (F-A)
Cost: 124,032 tokens, 53 tool uses. Analysis appended to DECISIONS OPEN-47 ("P3-T1e analysis"); no contract change.
Findings: stock follows the plain SC5 form (u0 / (111120·cos φ)); its latitude-dependent error is float32 x storage
(x += dx per step at |x| ~ 91: 145.70/145.45/145.20 ulp per step rounded to 146/145/145 -> ratios 1.00204/0.99691/
0.99860, 267 m max, exactly as measured); the 12 deletions come from F-A's mbathy = K = 5 (depthw 0..40 m); KELP's
fac = 1.000710254 is real and kept by G2.1.
Options: (1) describe what exists (SC5·fac; SC4 (1) restated to 48 ids + 12 expected deletions); (2) RECOMMENDED: SC5
with fac, F-A mesh K = 6 with level 5 land (NEMO layout), float64 stock particle, new self-check stock vs plain form;
no gated number / tolerance / SC4 outcome changes; full F-A rebuild (attempt 2 of 2); (3) mesh radius = stock's
6366707.0195 m (fac = 1; KELP metric no longer measured); (4) gate fork vs KELP's run (repeats G2.1, R-006 unmet).
