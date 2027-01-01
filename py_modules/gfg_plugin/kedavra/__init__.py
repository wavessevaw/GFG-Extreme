"""KEDAVRA engine control, installer and HUD, vendored from GSF Kedavra (GPL-3.0-or-later)."""

PREDICTIVE_VERSION = 12


def compatible_status(st):
    """Boot confirmation and the presentation controller require the same protocol."""
    version, turns = st.get("predictive_version"), st.get("pulse_turns")
    return (st.get("lite_capable") is True
            and st.get("interpolation_only") is True
            and st.get("predictive") is False
            and type(version) is int and version == PREDICTIVE_VERSION
            and type(turns) is int and 0 <= turns <= 0xffffffffffffffff)
