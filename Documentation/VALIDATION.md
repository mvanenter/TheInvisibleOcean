# Evidence and scope

**Release checks.** Three source ZIPs passed CRC and existing SHA-256 checks. All six fleet downloads matched the archived provider MD5 values. Summing 36 monthly validation rows recovered the record count, hours and timing. Ranking the original 2024 atlas by density recovered 538. Recounting adjusted significance and intersecting both sets recovered 465 and 461. The release also checked the annual binary against the atlas, monthly totals and four seasonal densities against full-precision research tables. The on-site values use float32 for display.

Six synthetic tests from test_research.py passed in 18.31 seconds. The project-dependent test was omitted in staging. Edge loaded both root and /TheInvisibleOcean/ with a 390 × 844 mobile check. The test exercised layer selection, map navigation, popup picking, chart, monthly and seasonal playback, HTTP errors and console errors. [Mobile](../assets/mobile.png) · [Detail](../assets/detail.png) · [Subdirectory](../assets/worldTheInvisibleOcean.png)

**Original execution.** The earlier private suite reported 14 passes including direct spatial checks and an ArcGIS source audit. It preceded manual refinement. Neither that full suite nor the full 999,999-permutation computation was repeated for release. The release does not certify a deployed site, a fresh-machine rebuild or the current private ArcGIS project.
