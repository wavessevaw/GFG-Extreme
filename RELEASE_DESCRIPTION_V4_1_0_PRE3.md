# Kedavra Light Transport — experimental

Replaces Relight 2 regional exposure with a bounded additive RGB light-transport approximation. Two neighborhoods estimate brighter donors, with colored diffuse fill at the larger scale and chromaticity-gated local scattering at the smaller scale. No S-curve, sharpening, local contrast boost or dark contour subtraction. The effect estimates light only from the displayed SDR frame: no geometry, depth, real light sources or verified DLSS 5 equivalence.

Graphics → Kedavra Relight, OFF by default. HDR bypass. Existing SR.8.1 Intensive and frame generation unchanged. Install via Decky, reinstall Gamescope in Setup and reboot. Test with other grades off first. CPU examples on two photographed game frames and two photos show local colored fill, not a physical relight. Sixteen sampled positions, existing grade dispatch (one if used alone), no temporal history or dedicated global buffer. Steam Deck execution time and motion stability remain unmeasured.

Experimental pre-release; v4.0.0 remains stable.
