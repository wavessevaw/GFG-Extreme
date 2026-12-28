"""KEDAVRA engine control, installer and HUD, vendored from GSF Kedavra (GPL-3.0-or-later)."""

PREDICTIVE_VERSION = 10


def compatible_status(st):
    """Boot confirmation and the presentation controller require the same protocol."""
    version, turns = st.get("predictive_version"), st.get("pulse_turns")
    return (st.get("lite_capable") is True
            and type(version) is int and version == PREDICTIVE_VERSION
            and type(turns) is int and 0 <= turns <= 0xffffffffffffffff)
