"""Research scheduler: change only the due time of a legacy periodic search.

A successful advance is not a TDP write. All actual probe execution, limits,
failure recovery and persistent learning belong to Build 18.
"""
from gfg_plugin.governor import FLOOR_BACKOFF_S,FLOOR_BACKOFF_MAX_S

class ReleaseScheduler:
    def __init__(self,policy="strict"):
        if policy not in ("strict","rehab"):
            raise ValueError("invalid policy")
        self.policy=policy
        self.pending=False
        self.last=-1e9

    def advance(self,g,now,t,memory,assessment,verdict,temp):
        if (self.pending or not g.owned or g.paused or g.hold or g.restore_pending or
                g.acquisition_restore is not None or not g.stable or g.search_probe or
                g.probe_from is not None or g.objective not in ("battery","autopilot") or
                g.tdp is None or g.cap<=0 or g.warm or g.thermal_ceiling is not None or
                temp is None or temp>=78 or not verdict or not g._search_healthy(verdict)):
            return False
        # Never shorten a failed periodic search's backoff. Native acquisition
        # and a due legacy search are always left alone.
        due=g.search_at.get(g.cap,now+8)
        if due<=now or g.search_failures.get(g.cap,0)>0 or now-self.last<8:
            return False
        if not memory.can_release(t,g.tdp,assessment):
            return False
        target=g.tdp-1.
        low=g._limits()["low"] or 4.
        if target<low-.05:
            return False
        floor=g._floor(g.cap)
        if target<floor-.05:
            if self.policy!="rehab":
                return False
            # One early ordinary periodic probe may re-evaluate an old
            # acquisition floor only above a recent proven anchor. Do not
            # alter or remove that floor in anticipation of success.
            old=g.floors.get(g.cap)
            if not old or memory.anchor is None or target<memory.anchor-.05:
                return False
            failed_at=old[1]-min(FLOOR_BACKOFF_MAX_S,FLOOR_BACKOFF_S*2**min(3,max(0,old[2]-1)))
            if now-failed_at<30:
                return False
        # Minimum forecast risk over the short horizon; avoid a probe when a
        # repeated intermittent stall is already visible in recent evidence.
        down,hold=assessment["predictions"][:2]
        if down["mean"][3]-.5*down["spread"][3]<.91 or hold["mean"][3]<.93:
            return False
        if g._verified().get("external_change") or not g._act().get("owned"):
            return False
        g.search_at[g.cap]=now
        self.last=now
        return True
