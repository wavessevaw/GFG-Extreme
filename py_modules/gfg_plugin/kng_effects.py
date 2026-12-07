"""Paired action-effect uncertainty from the same three factorized models.
Absolute prediction errors are correlated across actions; do not add their
spreads as though the predictions were independent. Agreement is not calibration.
"""
from .kng_factorized import FactorizedEnsemble

class EffectEnsemble(FactorizedEnsemble):
    def predict(self,history,actions):
        states=[m.encode(history) for m in self.models]
        # All controller calls use the fixed [-1, hold, +1, +2] action order.
        if len(actions)!=4 or abs(actions[1][1])>1e-8:
            return super().predict(history,actions)
        ys=[[m.decode(s,a) for m,s in zip(self.models,states)] for a in actions]
        base=ys[1]
        out=[]
        for rows in ys:
            effects=[[a-b for a,b in zip(row,ref)] for row,ref in zip(rows,base)]
            out.append(dict(mean=[sum(v)/3 for v in zip(*rows)],
                spread=[max(v)-min(v) for v in zip(*rows)],
                effect=[sum(v)/3 for v in zip(*effects)],
                effect_min=[min(v) for v in zip(*effects)],
                effect_max=[max(v) for v in zip(*effects)]))
        return out
