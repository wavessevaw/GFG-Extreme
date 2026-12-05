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

## Governor and Pilot evidence review
- Incomplete PACE on an actively generated display no longer proves a healthy point. Native FPS shortfall and thermal guards remain effective; no-data is not a power failure.
- An inconclusive promotion trial returns to its prior point after a 30 s safety timeout. Ordinary 6 s trials, TDP steps, FPS/PACE thresholds and mode preferences are unchanged.
- Incomplete Governor verdicts reset the continuous health proof. Three additional tests cover missing PACE, generation-off and trial timeout.
- Floor expiry versus stable lock is a policy choice with prior regressions in Unified; deferred rather than silently changing the original power behavior.

## Autopilot / Boost lifecycle
- Invalid battery and thermal values no longer corrupt Autopilot hysteresis or abort its tick.
- Boost is explicitly disarmed on controller loss without restoring over an external owner, and stopped during Steam UI / app transitions / stale status. Partial command failure attempts to restore the prior policy.
- Stop keeps ownership of its worker and descriptors until the worker actually exits; no new reader is started over a live one. Input timers are reset on disable and when all input devices disappear.
- Tests cover non-threaded stop, controller loss, partial command failure and malformed sensor values. Actual input device timing remains a hardware check.

## CPU/GPU frequency review
- Rejected GPU trials restore the exact previous manual limit or original automatic mode, including steps based on observed frequency rather than a fixed 100 MHz delta.
- Pending restoration prevents new clock experiments; stale draw/FPS history is cleared when eligibility is lost. Malformed SplitMemory pair data cannot interrupt the service.
- Frequency thresholds and step policy unchanged. Added two fake-session-bus regressions; hardware verification remains required.

## RC.2 lifecycle and sensor review
- Installer, uninstaller, diagnostic read and periodic boot confirmation now share a separate async lock; service tick lock is not extended to periodic health work. Cancellation drains active workers as before.
- Status read uses fstat of the opened descriptor; non-object, oversized or far-future files cannot masquerade as fresh engine data.
- Nonfinite numeric sensors, truncated CPU rows and impossible CPU utilization deltas are rejected. No change to power thresholds or sensor polling periods.
- New tests cover installer serialization, invalid/future status and malformed sensor data. Hardware validation and combined release package still pending.

## RC.2 fault windows and Steam IPC
- GPU over-budget and ring-miss deltas now come from the same time and context window as FPS; rate-normalized rather than counting a multi-second gap as one tick. Removed redundant separate counter state.
- Missing Governor evidence breaks a consecutive failure streak without a TDP increase. Backoff calculation saturates before exponentiation, preserving the existing 300–1800 s schedule.
- SR preparation removes one duplicate property read per game and awaits native property commands before readback. With SR globally off and no enabled per-game profile, the periodic reconcile does not scan the library. Existing restoration journal remains authoritative.
- Three new backend tests. Existing frontend launch/global restoration tests are required before packaging.
