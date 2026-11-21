# P1-T7 Run the G1.3 and G1.5 report scripts — data-clerk (haiku, low)
Brief: briefs/P1-T7-data-clerk-reports.md · Main checkout at fce05fe0 · Commits: none
Cost: 15,865 tokens, 7 tool uses, 71 s (conductor, from agent usage)
## Result
PASS — both scripts exit 0 (G1.3 ~42.8 s, G1.5 ~0.27 s); tools/ clean; output dir new.
## What changed
/home/danliba/data/derived/p1/reports/ (new, mode 644):
| file | bytes | sha256 |
|---|---|---|
| P1-G1.3-maps-mean.png | 2156384 | e7a7ec7b367c62c1dbabdcc3f40040f1786d1c490ac6bf527a64407e85e1111c |
| P1-G1.3-maps-record0.png | 2090750 | adbd40d12ebe42dad6a9714e38e6ade3043af5e044bb6eda02011b3fdde10ec4 |
| P1-G1.3-nondivergence.png | 268953 | fcd39a0e7427c27e9ce0d96c19fc83e556ce263fc98672a360cb445626c9339b |
| P1-G1.3-surface-residual.png | 555213 | b812301c81574c1775ad2d7a4da4c78510ecf012cadf8912b36a5626ff81071c |
| P1-G1.3-w-comparison.json | 306991 | 993211a666c14a80d617d3e8a13442c99baf477ab68aba48adfd720f6b26ed96 |
| P1-G1.3-w-comparison.md | 22328 | 0cb77be733112bc63f9b827399e12d508dc579a0d0ae078c54e88aaef1b46b78 |
| P1-G1.5-mercator.json | 3182 | 2370fccba8ad6cc672fc6250cd1e9883baf59efb77958e47031111577e89f692 |
| P1-G1.5-mercator.md | 2120 | 5efd3faf672963589dabe0d7e86ecc8ce0fc59a14e48c5a370062fe0044cb7a0 |
Conductor copied the two .md files to orchestra/reports/ (sha256 identical). G1.5 verdict line (md line 33):
"Regular Mercator mesh: **yes**" (verdict_regular_mercator true in the JSON).
## Contract issues
none
