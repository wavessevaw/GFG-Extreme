# RC.2 integrated candidate

- RC.1 baseline (global Steam resolution): 4d3f4a1d54fe6e5e9296352ef9f0bc4721d80d57.
- Backend review integrated and tested: 7040feab03dca47d116ff95fc7ff05daed10ed0c, subsequent lifecycle fixes 0b3dafde01d4791e5b9cdd9a7835754fdb09674e (CI 47460701105 success).
- Engine: a945affff0a95327eb5278ac25521213b745dc08 (Gamescope build and unit tests successful, run 47460852937).
- New candidate uses unchanged original shader source and checks all embedded shader bytes against Audit.2; also replays 60 paired image/mode combinations.
- Packaging gates: full backend and frontend tests, repeatable ZIP, real loader checks, simulated system-service upgrades from RC.1/Audit.2, software Vulkan, pixel identity. No release publication.
- Physical Deck: actual TDP behavior, latency, sleep/resume, full-duration memory stress, image and Steam API behavior still require verification. Software Vulkan timings are not Deck performance measurements.
