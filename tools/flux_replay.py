"""Governor integration replay with the repository's existing virtual Deck and ideal KMS timestamps.
Run in the checkout to be assessed with PYTHONPATH=.:py_modules. No device performance claims.
"""
from sandbox.run import make_rig
from sandbox.vdeck import VGame
from statistics import mean
import sys


def virtual_kms(rig):
    raw=rig.engine.status
    def status():
        st=raw()
        if 'flips' in st:
            gen=st['flips']-st['real']-st['repeat']
            st.update(vector_between=gen,flip_ontime=st['flips']-st['repeat'],flip_ns=st['time_ns'],
                      flip_cut=0,flip_missed=0,flip_real=st['real'],flip_repeat=st['repeat'],flip_unknown=0,
                      flip_uneven=0,flip_gen=gen)
        return st
    rig.engine.status=status


def exercise(fps,mode='battery',hz=90,seconds=300,trace=False):
    load=lambda t: 1.
    if fps=='swing':
        load=lambda t: [1.,.62,.92,.75][int(t//35)%4]
        fps=49
    game=VGame('flux',fps,noise=.008,load=load)
    rig=make_rig(game,objective=mode,split=False,gpu_clock=False,refresh=hz)
    virtual_kms(rig)
    rows=[]
    for i in range(seconds):
        rig.engine.step()
        rig.sensors.step()
        snap=rig.service.tick()
        gov=snap["governor"]
        if trace and (i < 25 or i%10==0):
            print(i,gov.get('implementation'),gov.get('tdp_w'),gov.get('flux'),snap["pilot"]["point"],snap['live'])
        rows.append((rig.power.draw,rig.engine.rate,rig.power.tdp))
        rig.clock.t+=1
    policy=gov.get('implementation','original')
    rig.service.stop()
    assert rig.power.tdp==rig.power.user_tdp
    return policy,*(round(mean(a),2) for a in zip(*rows)),sum(v[1]<27 for v in rows),rig.power.writes


if __name__=="__main__":
    if 'trace' in sys.argv:
        exercise(39,seconds=80,trace=True)
    else:
        print('mode,hz,full_power_parameter,controller,model_draw,model_native,model_limit,s_below_27,writes')
        for mode,hz in [('battery',90),('autopilot',90),('battery',60),('balanced',90)]:
            for fps in [28,30,31,33,35,37,39,42,45,55,80,'swing']:
                print(mode,hz,fps,*exercise(fps,mode,hz),sep=',')
