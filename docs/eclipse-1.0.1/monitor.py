#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional read-only summary of Eclipse 1.0.1 KMS counters. No device input, network or writes."""
import argparse
import json
import os
from pathlib import Path
import time

COUNTERS = ('flips','flip_ontime','flip_real','flip_gen','flip_repeat','flip_missed',
            'flip_uneven','flip_unknown','sources','predict_late','predict_project',
            'predict_queued_bridge','predict_pressure')
CONTEXT = ('app_id','refresh_ns','policy','req_multiplier','req_base_fps','req_auto_floor')


def usable(s):
    return (s.get('engine')=='kedavra-gamescope' and s.get('predictive_version')==7
            and s.get('state')=='active' and s.get('steam_ui') is False
            and s.get('app_id') not in (None,0,769) and all(k in s for k in CONTEXT)
            and all(type(s.get(k)) is int and s[k]>=0 for k in (*COUNTERS,'flip_ns','time_ns','refresh_ns'))
            and s['refresh_ns']>0 and s['flip_ns']>0)


def interval(a, b):
    if not (usable(a) and usable(b)) or any(a[k]!=b[k] for k in CONTEXT):
        return None
    wall=b['time_ns']-a['time_ns']
    dt=b['flip_ns']-a['flip_ns']
    period=b['refresh_ns']
    d={k:b[k]-a[k] for k in COUNTERS}
    if not (2e8<=wall<=5e9 and dt>0 and abs(dt-wall)<=1.5*period) or min(d.values())<0:
        return None
    if d['flip_unknown'] or d['flips']!=d['flip_real']+d['flip_gen']+d['flip_repeat']:
        return None
    if d['flip_ontime']>d['flips']-max(d['flip_repeat'],d['flip_uneven']):
        return None
    d['slots']=max(d['flips']+d['flip_missed'], round(dt/period))
    if not d['slots'] or not d['flips']:
        return None
    d['seconds']=wall*1e-9
    return d


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    default=Path(os.environ.get('XDG_RUNTIME_DIR',f'/run/user/{os.getuid()}'))/'kedavra-status.json'
    parser.add_argument('--path',type=Path,default=default)
    parser.add_argument('--seconds',type=int,default=60,choices=range(3,3601),metavar='3..3600')
    args=parser.parse_args()
    stop=time.monotonic()+args.seconds
    prev=None
    good=slots=invalid=0
    print('elapsed_s,real_fps,new_fps,pace_pct,good,slots,repeats,missed,uneven,late_analysis,queued,pressure,projections',flush=True)
    total=0.
    while time.monotonic()<stop:
        try:
            s=json.loads(args.path.read_text())
        except (OSError,ValueError):
            s=None
        if not isinstance(s,dict) or not usable(s):
            if prev is not None:
                invalid+=1
                prev=None
        elif prev is None:
            prev=s
        elif s['time_ns']!=prev['time_ns']:
            d=interval(prev,s)
            prev=s
            if d is None:
                invalid+=1
            else:
                good+=d['flip_ontime']
                slots+=d['slots']
                t=d['seconds']
                total+=t
                print(f"{total:.3f},{d['sources']/t:.2f},{(d['flip_real']+d['flip_gen'])/t:.2f},"
                      f"{100*d['flip_ontime']/d['slots']:.3f},{d['flip_ontime']},{d['slots']},"
                      f"{d['flip_repeat']},{d['flip_missed']},{d['flip_uneven']},{d['predict_late']},"
                      f"{d['predict_queued_bridge']},{d['predict_pressure']},{d['predict_project']}",flush=True)
        time.sleep(.25)
    if not slots:
        raise SystemExit('No verified Eclipse 1.0.1 in-game intervals. Check the engine, status path and current session.')
    print(f'# Verified {total:.2f} s of {args.seconds} s. PACE on covered intervals {good}/{slots} = {100*good/slots:.4f}%. Discontinuities {invalid}.')


if __name__=='__main__':
    main()
