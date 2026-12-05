# 4.1.0 stabilization

Baseline: plugin 903a5bb5588b041cd94388827e78de1b3667135e; engine 6eb7d64c9c55922fa48a5880b431530e151f4e4c; Audit.2 archive SHA-256 b895f8994d8c440e2a81f5b9dba67be3f1bae69cca198aafd8061a43b472a42e.

1. Freeze original PG.3, Focus, Blade, FG, Governor and UI. RC identity gate compares actual packaged files with Audit.2. No Sep6 or Unified power algorithms.
2. Installation: carry forward tested low-space staging fix; verify interrupted preflight, clean install, upgrade, reinstall and rollback.
3. Rendering: replay control inputs, check exact shader identity, runtime state and presentation/caching regressions; investigate without changing image algorithms unless a defect is reproduced.
4. Power: unchanged Audit.2 controller, regression tests on modeled Deck; device verification required.
5. RC packaging: reproducibility, shader embedding, version coherence and frontend checks; physical Deck acceptance before official release.

Hardware acceptance: installation and reboot, eight SR/Focus/Blade combinations, 640p to 800p and FG, workload changes, HUD benchmark, telemetry, temperature and power. No hardware performance claim from software Vulkan or simulation. No official release automatically.

Persistence review: failed cache writes must not replace the previous valid file, leave staging files behind or rate-limit the next retry. Governor thresholds and decision code are unchanged.
