# Lite 4.1.1 research candidate

Native integration: c15a15e422a6738f43a36275c7e5952e71fb0120, on stable cb8cf10. Combined shader equivalence is a mandatory package gate. LDS and register changes need physical Deck timing; no GPU performance claims from software Vulkan.

Governor: opt-in GFG_EXPERIMENTAL_HPCG=1. This is a conservative independently reviewed derivative, NOT the unverified R3 implementation. Existing ownership, recovery and thermal protections remain in charge. The predictor uses complete post-settle windows, bounded steps, and the original probe/floor machinery. It avoids R3's duplicated transaction state, unbounded context dictionaries and false cache freshness. No power savings claim. Do not set default until hardware A/B and safety validation.

The supplied R3 simulator bypassed the main safety tick for R2, used second-rate FPS as frame times, and exported aggregates, not raw runs. R3 results are not release evidence.

Backend: retain original Dash/HUD and tested memoization, omit unused GPU clock read, retain GPU discovery ordering and periodic boot health verification.

The existing sandbox.run file has no command-line entry point in Lite. The new compare_lite.py executes paired real Service simulations and checks 240 default-off trace identities against the exact released source. Metrics describe the virtual Deck, not hardware P99 or battery measurements.
