# Lite 4.1.1 research candidate

Native integration: c15a15e422a6738f43a36275c7e5952e71fb0120, on stable cb8cf10. Combined shader equivalence is a mandatory package gate. LDS and register changes need physical Deck timing; no GPU performance claims from software Vulkan.

Governor: enabled by default in the 4.1.1 Lite RC1 Service by maintainer request; GFG_EXPERIMENTAL_HPCG=0 explicitly restores legacy behavior. This is a conservative independently reviewed derivative, NOT the unverified R3 implementation. Existing ownership, recovery and thermal protections remain in charge. The predictor uses complete post-settle windows, bounded steps, and the original probe/floor machinery. It avoids R3's duplicated transaction state, unbounded context dictionaries and false cache freshness. No power savings claim. RC1 is a test build, not a hardware-validated stable release.

The supplied R3 simulator bypassed the main safety tick for R2, used second-rate FPS as frame times, and exported aggregates, not raw runs. R3 results are not release evidence.

Backend: retain original Dash/HUD and tested memoization, omit unused GPU clock read, retain GPU discovery ordering and periodic boot health verification.

The existing sandbox.run file has no command-line entry point in Lite. The new compare_lite.py executes paired real Service simulations and checks 240 default-off trace identities against the exact released source. Metrics describe the virtual Deck, not hardware P99 or battery measurements.

Independent development replay (240 runs per configuration): baseline 0.97250 model device Wh, 38.1103 base FPS, 25.0542 violation seconds, 11.5417 writes; recovery candidate 0.98116 Wh, 38.0335 FPS, 13.3708 violation seconds, 8.875 writes. Cyclic scenario improves from 85.05 seconds to 37.0 versus baseline 45.55. Heavy-to-light changes the chosen native point (38.857 vs 35.933 FPS); no equal-QoE claim. This is a development set, not independent final holdout. Default-on requested after these measurements; hardware validation still required.
