# P5-O1c — oracle-keeper — independent BC4 band check of F-B's release file (D-187 (1), report only)

**Goal.** Independently of the fork (no import of parcels or bench/; run through orchestra/bin/run-oracle only),
recompute MERGE_SPEC v1.68 BC4's layout-(c) eligible columns from the raw Peru mesh and check F-B's release file
/home/danliba/oracle-scratch/p5o1b/release_layout_c_100000.npz (sha256 452b7d30924fb45bc6647c6b7e9b24c6a98e1f0b94a2bfe9bd96e31f214079c2;
keys lon, lat, z, release_t) against it.
1. From the mesh files (find the Peru-crop mesh used by the fork / KELP under ~/data/derived/p0 and the raw
   ~/data/raw/PSY4V3R1_mesh_{hgr,zgr}.nc; state which you use and why): mbathy (or tmask sum), gdepw_0 / zw, e3t_0
   (partial bottom), glamf/gphif or the corner coordinates the C4 elements use. Build: element columns
   (1 <= j <= ny-1, 1 <= i <= nx-1), wet at the surface, within 3 cells (Chebyshev) of a land T column (rule-4 east
   wall counts as land) or within 3 cells of the S / N / W open edge (BC4 text, orchestra/contracts/MERGE_SPEC.md l. 3459).
2. Compare with the fork's mask WITHOUT running fork code: the number of eligible columns (the fork reported
   n_eligible 5328) and, for each released start, the element column containing (lon, lat) by your own point-in-cell
   test on the C4 corners; report starts outside your mask (count, first 20 ids), and starts with z outside
   [0, H) with H = zw[mbathy-1] + e3t_0[mbathy-1, j, i] (count, first 20), and the fraction in partial bottom cells.
3. Report-only: no gate, no golden write. If a mesh field you need does not exist in the raw files, say so and use
   the derived mesh file, naming the dependence on tools/make_kelp_mesh.py (R-001).

**Files to read.** MERGE_SPEC BC2, BC4, C4, CV4, v1.5 W1, S8; bench/release_case2.py (read only, to understand,
never import); ~/data/raw/README.md; ~/data/derived/p0 MANIFEST/PROVENANCE.
**Files you may write.** oracle/p5_band_check.py (new); scratch /home/danliba/oracle-scratch/p5o1c/.
**Machine.** Light (numpy on a 2-D mesh); no lock needed unless it exceeds ~1 GB RSS, then lock.py machine. One
command per Bash call, no pipes; Write for scripts; never kill; a refused command: stop and report.
**Contract sections.** BC2, BC4, C4, CV4, W1, S8. **Tests.** none (report). **Attempt budget.** 2.
**Dependencies.** P5-O1b run 2 scratch outputs. **Out of scope.** fork code, golden data, KELP runs, chattr.
**Report.** Final message = section 8 report (mask size, mismatches, z checks, partial-bottom fraction, files used);
saved as orchestra/reports/P5-O1c-oracle-keeper.md. Commit oracle/p5_band_check.py alone with a plain git commit.
