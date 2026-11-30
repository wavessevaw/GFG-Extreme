# GFG Extreme 4.0.3 — Independent Kedavra Focus

- Preserves the 4.0.2 PG.3 model, trained weights and adaptive texture refinement unchanged.
- Restores the genuine Kedavra Focus as an independent post-process after PG.3 at 1280×800.
- SR activation automatically enables Focus; it can be disabled or re-enabled at any time using the existing Focus switch.
- With SR disabled, the saved standalone Focus preference is restored.
- Focus telemetry now counts actual Focus processing, not PG.3 dispatches.
- Existing FG, power control, resolution management, HDR bypass and GPU budget safeguards retained.

Focus adds a GPU pass when enabled. Combined hardware timing is not yet verified; the existing budget fallback remains active. No change to PG.3 itself.

Install `GFG-Extreme-v4_0_3.zip` via Decky, then Setup → Engine Install → Reinstall and reboot. Verify `SHA256SUMS.txt`.

[Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/0c520e3908796fe52d30253bc30a5a04103249f3) · [Engine validation](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46393489375)
