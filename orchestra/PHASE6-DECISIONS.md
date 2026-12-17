# Phase 6 (larval biology): the user's structure decisions

Decided by the user on 2026-12-16 (in the advisor session), as input for the Phase 6 contract. This file answers open decisions 1–5 in `orchestra/PHASE6-NOTES.md` and adds the details behind them.

**Contract vs settings:** the contract fixes only the form of each equation. Every number is a run setting (config), chosen later and changeable without code changes.

## Ground rules
- **Clean-room.** Equations come from Ichthyop's documentation and the published papers, never from its Java source. Ichthyop is GPL; the fork is MIT (Parcels) plus BSD (KELP).
- **Language and parity.** Written in numba-cuda, like the rest of the fork. CPU and GPU must match bit for bit.
- **Ichthyop comparison.** Ichthyop is compared statistically, run as a black box on the same forcing, with corrected W (Wc).
- **Ichthyop as a special case.** Each new behaviour has a setting that reproduces Ichthyop's behaviour, so the comparison stays possible.

## Decisions

### 1. Dead larvae are kept
`stage = 0`, recording the time, position and cause of death: lethal temperature, beached, or left the domain. Biology kernels exit early for dead larvae (see PHASE6-NOTES).

### 2. Growth: Ichthyop's linear law (Lett et al. 2008), food off
ΔL = [C1 + C2 · max(T, T_thres)] · Δt. The max term keeps a minimum growth rate in cold water.

- Settings: C1, C2, T_thres, and the stage lengths (length at hatch, yolk-sac to feeding).
- No published Ichthyop parameter set for jack mackerel was found. Parada et al. (2017) fitted a reparameterized von Bertalanffy model, but to juveniles from the fishery, not to larvae. The values will be fitted from larval growth data later (the user's choice).

### 3. Vertical behaviour: target depth plus swimming speed
- Eggs and yolk-sac larvae are passive. They move with the currents, including Wc.
- Feeding larvae swim toward a day or night target depth at a maximum vertical speed v_max:
  - v_max = 0 gives passive larvae;
  - a very large v_max gives Ichthyop's instant move (Ichthyop places the larva straight at the target depth).
- Target depths are fixed, or set by age (a table). The age table is the simple way to get ontogenetic migration, with older larvae going deeper.
- If the target is deeper than the seafloor, the larva stays where it is.
- Sunrise and sunset are computed from each larva's longitude and the date, not from fixed clock hours. GLORYS time is UTC and Peru is UTC−5.
- Settings: day and night depths (fixed or by age), v_max, and the length at which migration starts (the feeding stage).
- Evidence is thin for *T. murphyi* larvae. *T. japonicus* larvae concentrate in the mixed layer, peaking at 10–30 m. *T. murphyi* adults off Peru are deeper by day and shallower by night under some conditions (adults, not larvae).
- Standard practice when behaviour data are thin: run passive and diel-migration scenarios, and report whether the Exp A vs B result depends on behaviour.

### 4. Lethal temperature with an exposure time D
- Death after D consecutive hours outside [cold, warm]. The counter resets when the larva is back in range.
- D = 0 reproduces Ichthyop's instant death.
- One extra per-particle variable: hours outside the range.
- Settings: cold and warm limits (constant, or by age or length class) and D.
- A full thermal-death-time model (hotter water kills faster) is possible later. It is not in Phase 6.

### 5. Recruitment is computed after the run, not in the kernel
- Done by a post-processing script on the output (position, depth, length, stage, alive). No polygons on the GPU.
- Example rule: alive, length ≥ X or age ≥ Y, and inside a nursery polygon at some output time. Result: % recruited by release day and area, for Exp A and Exp B.
- The same script runs on Ichthyop's output, so the comparison uses one criterion.
- Known limit: the check happens only at output times (every 4–6 h).
- What the kernel must deliver: the output variables above.

### 6. Vertical turbulent mixing (random walk), after diel migration
- One scheme with the Visser (1997) dKz/dz correction. It uses the existing counter-based random number generator, so CPU = GPU stays bitwise.
- The **Kz source** is a run setting:
  - **constant Kz (the default)**, Parcels-style uniform diffusivity; the Visser correction is then exactly zero;
  - **Kz from a NetCDF file** (file + variable name), on W points.
- **Sub-steps:** where Kz is large (up to 10 m²/s in convective mixing), the random walk needs sub-steps shorter than the 20-minute advection step, so each jump stays smaller than the layers and the Visser scheme stays accurate. Include this in the contract proposal.
- **Boundaries:** propose a reflection rule at the surface and the seafloor, for the user's approval.
- **Testing now:** build the file option and test it with synthetic Kz files (analytic depth profiles) on the mesh, using Visser's well-mixed test: an evenly spread particle distribution must stay even.
- **The real NEMO Kz** is downloaded by the user at the very end, a settings change with no code change:
  - OPeNDAP: `http://tds.mercator-ocean.fr/thredds/dodsC/glorys12v1-free-daily-gridKZ`
  - variable `votkeavt` (Vertical Eddy Diffusivity, m²/s, the tracer diffusivity avt)
  - 50 `depthw` levels (W points); native 4322 × 3059 ORCA12 grid (`nav_lon`, `nav_lat`)
  - daily means (`interval_operation 86400`); fill value 9.96921e36; valid range [−10, 10]
  - 9121 daily values; the sample file is dated 2017-12-18. If it starts in 1993, it ends around 2017-12-20, so the 2017–2018 seasons may need constant Kz or a climatology. Check the first and last time values.
  - Crop with the same i/j indices as U/V/T. About 27 MB a day for the Peru box.
  - Check before use: whether "free" means a run without data assimilation (compare with the U/V/T dataset IDs).

## Order (80/20)
1. GPU temperature sampling (`thetao`).
2. Stage, age and length, with lethal temperature (D) and the growth law.
3. Diel migration with v_max.
4. Vertical random walk: constant Kz first, then the file option tested with synthetic Kz.
5. Corrected W (Wc) everywhere.
6. First October 2013 Exp A/B prototype run, with a CPU vs GPU bitwise check at each step.
7. Recruitment script; the Ichthyop comparison (install Java and Ichthyop via pixi, no sudo; confirm the licence; run Ichthyop on Wc); refinements.

## Still open (the user's choice, later)
- Jack mackerel parameter values: C1, C2, T_thres, stage lengths, day and night depths, v_max, lethal limits, D, constant Kz.
- The boundary reflection rule (approve at the contract checkpoint).

## Sources
- Ichthyop processes documentation: https://ichthyop.github.io/ichthyop/process.html
- Lett et al. 2008, Ichthyop: https://www.brest.ird.fr/personnel/ppenven/publications/lett_ems2008.pdf
- Parada et al. 2017, jack mackerel Lagrangian model: https://doi.org/10.1093/icesjms/fsx065
- *T. japonicus* larvae vertical distribution: https://link.springer.com/article/10.1111/j.1444-2906.2006.01191.x
- Dioses 2013, *T. murphyi* off Peru: https://biblat.unam.mx/en/revista/revista-peruana-de-biologia/articulo/patrones-de-distribucion-y-abundancia-del-jurel-trachurus-murphyi-en-el-peru
- Leis 2021, larval behaviour in biophysical models: https://www.mdpi.com/2673-1924/2/1/1/htm
- Paris, Chérubin & Cowen 2007: https://int-res.com/abstracts/meps/v347/p285-300
