# Deep engineering review — phase 1

Base: RC.1 2cb600a72e71f1abcb960f98f3f51cb9fa8435e1. Shipping RC branch is unchanged.

Confirmed source defects addressed:
- Rates: cross-app / Steam UI / display state intervals attributed to the next context; short polls overwrite the baseline before minimum duration.
- GameBook: damaged sessions and numeric fields can crash profile reads; nonfinite or enormous numbers cannot become learned hints.
- Settings: infinity in integer fields raises OverflowError during normalization.

Pending review, not claimed fixed:
- Benchmark: presented vs recorded frame counters, SR/Blade context, persistence and restore sequencing.
- Governor: distinguish unavailable PACE during FG from intentional FG-off; analyze stable-point floor expiry without changing original power strategy.
- Service/Pilot/Boost/clock ownership and session transitions; concurrency and exception cleanup.
- Gamescope scheduler, Vulkan allocation/retirement, presentation attribution, SR budget and cache. Keep original PG.3/Focus/Blade.
- Installer and frontend: stress transition failures, Steam property receipt recovery, runtime lifecycle.
- Physical Deck: input latency, actual power and rendered image; software validation cannot replace hardware.

## Benchmark review
- Display verification now uses presented counters, not merely scheduled generation. Missing/unknown FG presentations leave the measured point provisional.
- Accepted benchmark context includes SR, Blade and FG selection; legacy records without these fields are not silently reused.
- Profile and accepted benchmark saved in one atomic settings transaction. New regression tests cover data ownership, display evidence and context.
- Governor thresholds, TDP policy and shader algorithms unchanged. Actual device behavior remains unverified.
