# Native Super Resolution · 4.0.0 RC2

Enable **Graphics → Super Resolution → Auto** after installing the bundled Gamescope runtime and rebooting. On the normal Steam library launch path GFG records the signed-in user's original settings, requests 1024 × 640 and checks Steam's internal-display override before calling RunGame. Other launch surfaces receive a best-effort notification. A game can ignore the request or render internally at a different size. Check the submitted surface in Graphics.

Temporal reconstruction requires a fullscreen 1024 × 640 SDR layer at 1280 × 800, Focus, usable real history and a compatible post chain. RC2 replaces the iterative PCG solve with phase-specific separable reconstruction of the four observed lattices. The runtime banks one 8-bit signed-luma correction per real anchor and reprojects valid corrections using the existing pair selection. Cuts, conflicting observations and GPU budget pressure can invoke spatial fallback. HDR and unrelated display sizes follow their normal paths.

### Rollback

Turn Auto off in the same Steam account and check that the per-game settings return. Reinstall the SR.6 Cached plugin ZIP, reinstall its matching Gamescope from Setup, then reboot. To return to stock Gamescope use the runtime removal option in Setup. If the frontend was interrupted, load the plugin in the same account with Auto off so it can retry outstanding restorations.

[SR.6 reference build](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46138074808) · [RC1 reference audit and measurements](docs/sr-rc1/README.md)

RC2 passes the engine and Vulkan checks, but comparative Deck performance, quality and battery life remain to be verified. [RC2 engine build](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46231951111).
