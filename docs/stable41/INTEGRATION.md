# RC.2 integration staging

RC.1 base: 4d3f4a1d54fe6e5e9296352ef9f0bc4721d80d57 (global Steam resolution change).
Backend review: 7040feab03dca47d116ff95fc7ff05daed10ed0c (CI success, run 47457752111).
The branches have no overlapping changed paths relative to 2cb600a72e71f1abcb960f98f3f51cb9fa8435e1.
Engine candidate: 8379cbec4ea6cbfa61832aadba64514479c1c27d (full build pending, run 47459747132).

This branch is integration staging only. Package version remains RC.1 until the new engine has passed validation and an RC.2 packaging workflow is added. Do not publish a stable release from this branch. Existing RC.1 remains unchanged. Next gates: combined frontend/backend CI, engine runtime verification and baseline pixel/FG regressions, physical Steam Deck acceptance. No shader changes or new power strategy.
