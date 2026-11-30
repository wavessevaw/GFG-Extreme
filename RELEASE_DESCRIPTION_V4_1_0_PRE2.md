# Kedavra Relight 2 — experimental

Replacement of the first Relight operator. Uses a range-weighted regional luminance estimate at two spatial scales and bounded multiplicative RGB exposure. No Laplacian, contact-edge subtraction, isolated-pixel specular enhancement or sharpening. The original lighting and material geometry are not recovered from RGB; this is a perceptual approximation, not DLSS 5.

Graphics → Kedavra Relight, OFF by default. SDR only. Stable SR.8.1 Intensive and existing frame generation remain unchanged. Install this ZIP via Decky, reinstall Gamescope in Setup and reboot. Compare with all other grading filters off first.

Six photographic CPU previews and synthetic step checks support the revised operator; no aligned DLSS 5 ground truth or physical Deck timing is available. The sixteen extra sampled positions per affected pixel and any existing post buffers are not free. With Relight disabled the grade bit is clear. The existing Focus policy controls placement of the grade chain.

Experimental; v4.0.0 remains the stable release.
